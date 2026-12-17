def test_admin_and_customer_can_read_their_own_data(admin, customer):
    assert admin.get("/customer/backoffice/customers").status_code == 200
    profile = customer.ok("/customer/storefront/customer/profile")
    assert profile["username"] == customer.username
