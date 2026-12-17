"""Media: image upload (admin), metadata, file download and deletion."""
from urllib.parse import urlparse

import pytest

from async_support import png_bytes
from conftest import unique

MEDIAS = "/media/medias"


def phone_category_media_id(anonymous):
    categories = anonymous.ok("/product/storefront/categories")
    return next(c["categoryImage"]["id"] for c in categories if c["slug"] == "phone")


def upload(admin, file_name, content, content_type="image/png", **data):
    return admin.post(MEDIAS, files={"multipartFile": (file_name, content, content_type)}, data=data)


def test_metadata_of_sample_media(anonymous):
    media_id = phone_category_media_id(anonymous)
    media = anonymous.ok(f"{MEDIAS}/{media_id}")
    assert media["id"] == media_id
    assert media["fileName"] == "phone_category.jpg"
    assert media["mediaType"] == "image/jpeg"
    assert media["caption"] is None
    assert urlparse(media["url"]).path.endswith(f"/medias/{media_id}/file/phone_category.jpg")


def test_metadata_by_ids_skips_unknown_ids(anonymous):
    media_id = phone_category_media_id(anonymous)
    listed = anonymous.ok(MEDIAS, params={"ids": f"{media_id},987654321"})
    assert [m["id"] for m in listed] == [media_id]
    assert listed[0]["fileName"] == "phone_category.jpg"
    assert listed[0]["url"].endswith(f"/medias/{media_id}/file/phone_category.jpg")


def test_metadata_by_unknown_ids_is_not_found(anonymous):
    assert anonymous.get(MEDIAS, params={"ids": "987654321,987654322"}).status_code == 404


def test_unknown_media_is_not_found(anonymous):
    assert anonymous.get(f"{MEDIAS}/987654321").status_code == 404


def test_upload_rejects_non_image_type(admin):
    r = upload(admin, f"{unique('doc')}.txt", b"hello", "text/plain")
    assert r.status_code == 400
    assert any("File type not allowed" in e for e in r.json()["fieldErrors"])


def test_upload_rejects_bytes_that_are_not_an_image(admin):
    r = upload(admin, f"{unique('img')}.png", b"not really a png", "image/png")
    assert r.status_code == 400


def test_upload_requires_admin(anonymous, customer):
    assert upload(anonymous, f"{unique('img')}.png", png_bytes()).status_code in (401, 403)
    assert upload(customer, f"{unique('img')}.png", png_bytes()).status_code == 403


def test_delete_unknown_media_is_not_found(admin):
    r = admin.delete(f"{MEDIAS}/987654321")
    assert r.status_code == 404
    assert r.json()["detail"] == "Media 987654321 is not found"


def test_anonymous_cannot_delete(anonymous):
    assert anonymous.delete(f"{MEDIAS}/987654321").status_code in (401, 403)


@pytest.mark.quirk
def test_any_logged_in_customer_may_delete_media(customer):
    # Only the upload path is restricted to administrators; deletion only needs a login.
    assert customer.delete(f"{MEDIAS}/987654321").status_code == 404


def test_upload_get_download_delete(admin, anonymous):
    content = png_bytes()
    file_name = f"{unique('img')}.png"
    r = upload(admin, file_name, content, caption="red square")
    assert r.status_code == 200
    created = r.json()
    assert created["fileName"] == file_name and created["caption"] == "red square"
    assert created["mediaType"] == "image/png"

    media = anonymous.ok(f"{MEDIAS}/{created['id']}")
    assert media["url"].endswith(f"/{file_name}")
    path = urlparse(media["url"]).path
    download = anonymous.get(path)
    assert download.status_code == 200
    assert download.content == content
    assert download.headers["content-type"].startswith("image/png")

    assert admin.delete(f"{MEDIAS}/{created['id']}").status_code == 204
    assert anonymous.get(f"{MEDIAS}/{created['id']}").status_code == 404
    assert admin.delete(f"{MEDIAS}/{created['id']}").status_code == 404


def test_upload_with_file_name_override(admin, anonymous):
    override = f"{unique('ov')}.png"
    r = upload(admin, "original.png", png_bytes(), fileNameOverride=f"  {override}  ")
    assert r.status_code == 200
    assert r.json()["fileName"] == override
    media = anonymous.ok(f"{MEDIAS}/{r.json()['id']}")
    assert media["url"].endswith(f"/{override}")
    admin.delete(f"{MEDIAS}/{r.json()['id']}")


def test_sample_media_file_is_downloadable(anonymous):
    media_id = phone_category_media_id(anonymous)
    media = anonymous.ok(f"{MEDIAS}/{media_id}")
    r = anonymous.get(urlparse(media["url"]).path)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/jpeg")
    assert r.content[:2] == b"\xff\xd8"


def test_download_name_is_case_insensitive(admin, anonymous):
    content = png_bytes(rgb=(1, 2, 3))
    file_name = f"{unique('img')}.png"
    created = upload(admin, file_name, content).json()
    try:
        r = anonymous.get(f"{MEDIAS}/{created['id']}/file/{file_name.upper()}")
        assert r.status_code == 200 and r.content == content
        assert r.headers["content-disposition"] == f'attachment; filename="{file_name.upper()}"'
    finally:
        admin.delete(f"{MEDIAS}/{created['id']}")


def test_gif_and_jpeg_types_are_accepted_by_type_check(admin):
    # A PNG body declared as GIF still decodes as an image, so the upload is accepted and stored as GIF.
    r = upload(admin, f"{unique('img')}.gif", png_bytes(), "image/gif")
    assert r.status_code == 200
    assert r.json()["mediaType"] == "image/gif"
    admin.delete(f"{MEDIAS}/{r.json()['id']}")


def test_metadata_by_ids_includes_uploaded_media(admin, anonymous):
    a = upload(admin, f"{unique('img')}.png", png_bytes(), caption="a").json()
    b = upload(admin, f"{unique('img')}.png", png_bytes(), caption="b").json()
    try:
        listed = anonymous.ok(MEDIAS, params={"ids": f"{a['id']},{b['id']}"})
        assert {(m["id"], m["caption"], m["fileName"]) for m in listed} == {
            (a["id"], "a", a["fileName"]), (b["id"], "b", b["fileName"])}
    finally:
        admin.delete(f"{MEDIAS}/{a['id']}")
        admin.delete(f"{MEDIAS}/{b['id']}")


@pytest.mark.quirk
def test_download_with_wrong_file_name_is_a_server_error(admin, anonymous):
    created = upload(admin, f"{unique('img')}.png", png_bytes()).json()
    try:
        assert anonymous.get(f"{MEDIAS}/{created['id']}/file/other.png").status_code == 500
    finally:
        admin.delete(f"{MEDIAS}/{created['id']}")


@pytest.mark.quirk
def test_download_after_delete_is_a_server_error(admin, anonymous):
    file_name = f"{unique('img')}.png"
    created = upload(admin, file_name, png_bytes()).json()
    assert admin.delete(f"{MEDIAS}/{created['id']}").status_code == 204
    assert anonymous.get(f"{MEDIAS}/{created['id']}/file/{file_name}").status_code == 500


@pytest.mark.quirk
def test_file_name_with_path_is_a_server_error(admin):
    assert upload(admin, "../escape.png", png_bytes()).status_code == 500
