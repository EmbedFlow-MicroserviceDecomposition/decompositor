"""Flows that cross the customer and account resources."""
import pytest

from conftest import unique, unused_customer_id


def pairs(accounts):
    return sorted((a["id"], a["number"]) for a in accounts)


def view(api, cid):
    r = api.customers.get(f"/{cid}")
    assert r.status_code == 200
    return r.json()


def cached(api, pesel):
    return api.customers.get(f"/pesel/{pesel}").json()["accounts"]


@pytest.mark.parametrize("cid", [1, 2, 3, 4])
def test_customer_accounts_match_account_service(api, cid):
    direct = api.accounts.get(f"/customer/{cid}").json()
    assert pairs(view(api, cid)["accounts"]) == pairs(direct)


def test_new_accounts_appear_and_disappear_on_customer(api):
    customer = api.new_customer()
    cid = customer["id"]
    # Accounts left over for a reused id may exist, so compare with a baseline.
    before = pairs(view(api, cid)["accounts"])
    a = api.new_account(customerId=cid)
    b = api.new_account(customerId=cid)
    both = sorted(before + pairs([a, b]))
    assert pairs(view(api, cid)["accounts"]) == both
    assert api.accounts.delete(f"/{b['id']}").json() is True
    assert pairs(view(api, cid)["accounts"]) == sorted(before + pairs([a]))


def test_account_added_to_seed_customer_is_visible(api):
    a = api.new_account(customerId=3)
    assert (a["id"], a["number"]) in pairs(view(api, 3)["accounts"])


def test_deleting_customer_keeps_its_accounts(api):
    customer = api.new_customer()
    a = api.new_account(customerId=customer["id"])
    assert api.customers.delete(f"/{customer['id']}").json() is True
    assert api.accounts.get(f"/number/{a['number']}").json() == a


def test_account_for_nonexistent_customer_is_accepted(api):
    cid = unused_customer_id()
    a = api.new_account(customerId=cid)
    assert api.customers.get(f"/{cid}").status_code == 404
    assert api.accounts.get(f"/customer/{cid}").json() == [a]


def test_accounts_sent_with_customer_are_replaced_on_read_by_id(api):
    customer = api.new_customer(accounts=[{"id": 424242, "number": "sent-by-client"}])
    assert customer["accounts"] == [{"id": 424242, "number": "sent-by-client"}]
    assert "sent-by-client" not in [a["number"] for a in view(api, customer["id"])["accounts"]]
    assert api.accounts.get("/number/sent-by-client").status_code == 404


@pytest.mark.quirk
def test_list_and_pesel_show_accounts_from_the_last_read_by_id(api):
    """List and pesel lookup expose a stale copy saved by GET /{id}."""
    pesel = unique("pes")
    customer = api.new_customer(pesel=pesel)

    def listed():
        return next(c for c in api.customers.list() if c["pesel"] == pesel)["accounts"]

    assert listed() is None and cached(api, pesel) is None
    before = pairs(view(api, customer["id"])["accounts"])
    assert pairs(listed()) == before

    a = api.new_account(customerId=customer["id"])
    assert pairs(listed()) == before
    assert pairs(cached(api, pesel)) == before

    after = sorted(before + pairs([a]))
    assert pairs(view(api, customer["id"])["accounts"]) == after
    assert pairs(listed()) == after
    assert pairs(cached(api, pesel)) == after


@pytest.mark.quirk
def test_account_without_customer_id_breaks_every_customer_lookup(api):
    """One invalid account makes per-customer account queries fail for everyone."""
    customer = api.new_customer()
    api.create_raw(api.accounts, {"number": unique("acc")})
    assert api.accounts.get("/customer/1").status_code == 500
    assert api.customers.get("/1").status_code == 500
    assert api.customers.delete(f"/{customer['id']}").status_code == 500
    assert api.customers.get(f"/pesel/{customer['pesel']}").status_code == 200
    api.cleanup()
    assert api.customers.get("/1").status_code == 200
    assert api.customers.get(f"/pesel/{customer['pesel']}").status_code == 404
