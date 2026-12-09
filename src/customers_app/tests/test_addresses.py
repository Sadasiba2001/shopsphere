from src.customers_app.models import Address
from src.customers_app.tests.helpers import (
    ADDRESS_PAYLOAD,
    ADDRESSES_URL,
    CustomerApiTestCase,
    address_url,
    create_address,
)


def default_ids(customer):
    return list(Address.objects.filter(customer=customer, is_default=True).values_list("id", flat=True))


class AddressCreateTests(CustomerApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.customer)

    def test_first_address_becomes_default(self):
        response = self.client.post(ADDRESSES_URL, ADDRESS_PAYLOAD, format="json")

        self.assertEqual(response.status_code, 201)
        address = response.data["data"]["address"]
        self.assertTrue(address["is_default"])
        self.assertEqual(address["postal_code"], "411001")
        self.assertEqual(Address.objects.get(pk=address["id"]).customer, self.customer)

    def test_second_address_is_not_default_unless_requested(self):
        first = create_address(self.customer, is_default=True)

        response = self.client.post(ADDRESSES_URL, {**ADDRESS_PAYLOAD, "address_type": "WORK"}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["data"]["address"]["is_default"])
        self.assertEqual(default_ids(self.customer), [first.id])

    def test_new_default_address_replaces_previous_default(self):
        create_address(self.customer, is_default=True)

        response = self.client.post(ADDRESSES_URL, {**ADDRESS_PAYLOAD, "is_default": True}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(default_ids(self.customer), [response.data["data"]["address"]["id"]])

    def test_defaults_country_and_type(self):
        payload = {key: value for key, value in ADDRESS_PAYLOAD.items() if key not in ("country", "address_type")}

        response = self.client.post(ADDRESSES_URL, payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"]["address"]["country"], "IN")
        self.assertEqual(response.data["data"]["address"]["address_type"], "HOME")

    def test_required_fields_are_validated(self):
        response = self.client.post(ADDRESSES_URL, {}, format="json")

        self.assertEqual(response.status_code, 400)
        for field_name in ("full_name", "phone", "address_line1", "city", "state", "postal_code"):
            self.assertIn(field_name, response.data["errors"])

    def test_invalid_indian_pin_code_is_rejected(self):
        for postal_code in ("41100", "011001", "4110011", "41A001"):
            response = self.client.post(ADDRESSES_URL, {**ADDRESS_PAYLOAD, "postal_code": postal_code}, format="json")
            self.assertEqual(response.status_code, 400, postal_code)
            self.assertIn("postal_code", response.data["errors"])

    def test_foreign_postal_code_follows_general_format(self):
        valid = self.client.post(
            ADDRESSES_URL,
            {**ADDRESS_PAYLOAD, "country": "gb", "postal_code": "sw1a 1aa"},
            format="json",
        )
        invalid = self.client.post(
            ADDRESSES_URL,
            {**ADDRESS_PAYLOAD, "country": "GB", "postal_code": "!!"},
            format="json",
        )

        self.assertEqual(valid.status_code, 201)
        self.assertEqual(valid.data["data"]["address"]["country"], "GB")
        self.assertEqual(valid.data["data"]["address"]["postal_code"], "SW1A 1AA")
        self.assertEqual(invalid.status_code, 400)

    def test_invalid_phone_country_and_type_are_rejected(self):
        response = self.client.post(
            ADDRESSES_URL,
            {**ADDRESS_PAYLOAD, "phone": "12", "country": "IND", "address_type": "HOTEL"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        for field_name in ("phone", "country", "address_type"):
            self.assertIn(field_name, response.data["errors"])

    def test_protected_fields_cannot_be_mass_assigned(self):
        response = self.client.post(
            ADDRESSES_URL,
            {**ADDRESS_PAYLOAD, "customer": self.other_customer.id, "id": 999},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("customer", response.data["errors"])
        self.assertFalse(Address.objects.exists())


class AddressReadUpdateDeleteTests(CustomerApiTestCase):

    def setUp(self):
        super().setUp()
        self.home = create_address(self.customer, is_default=True)
        self.work = create_address(self.customer, address_type="WORK", city="Mumbai", postal_code="400001")
        self.foreign = create_address(self.other_customer, is_default=True)
        self.authenticate(self.customer)

    def test_lists_only_own_addresses_default_first(self):
        response = self.client.get(ADDRESSES_URL)

        self.assertEqual(response.status_code, 200)
        ids = [address["id"] for address in response.data["data"]["results"]]
        self.assertEqual(ids, [self.home.id, self.work.id])
        self.assertEqual(response.data["data"]["count"], 2)

    def test_retrieves_own_address(self):
        response = self.client.get(address_url(self.work.id))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["address"]["city"], "Mumbai")

    def test_updates_own_address(self):
        response = self.client.patch(
            address_url(self.work.id),
            {"city": "Thane", "postal_code": "400601"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.work.refresh_from_db()
        self.assertEqual((self.work.city, self.work.postal_code), ("Thane", "400601"))

    def test_partial_postal_code_update_uses_saved_country(self):
        response = self.client.patch(address_url(self.work.id), {"postal_code": "SW1A1AA"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("postal_code", response.data["errors"])

    def test_empty_update_is_rejected(self):
        response = self.client.patch(address_url(self.work.id), {}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_default_flag_cannot_be_changed_by_update(self):
        response = self.client.patch(address_url(self.work.id), {"is_default": True}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(default_ids(self.customer), [self.home.id])

    def test_set_default_moves_default_from_previous_address(self):
        response = self.client.post(address_url(self.work.id, "set-default"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["data"]["address"]["is_default"])
        self.assertEqual(default_ids(self.customer), [self.work.id])
        self.assertEqual(default_ids(self.other_customer), [self.foreign.id])

    def test_deletes_own_address(self):
        response = self.client.delete(address_url(self.work.id))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Address.objects.filter(pk=self.work.id).exists())
        self.assertEqual(default_ids(self.customer), [self.home.id])

    def test_deleting_default_promotes_newest_remaining_address(self):
        response = self.client.delete(address_url(self.home.id))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(default_ids(self.customer), [self.work.id])

    def test_deleting_last_address_leaves_no_default(self):
        self.client.delete(address_url(self.work.id))
        response = self.client.delete(address_url(self.home.id))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Address.objects.filter(customer=self.customer).exists())

    def test_cannot_access_another_customers_address(self):
        detail_url = address_url(self.foreign.id)

        self.assertEqual(self.client.get(detail_url).status_code, 404)
        self.assertEqual(self.client.patch(detail_url, {"city": "X"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(detail_url).status_code, 404)
        self.assertEqual(self.client.post(address_url(self.foreign.id, "set-default")).status_code, 404)
        self.foreign.refresh_from_db()
        self.assertEqual(self.foreign.city, "Pune")
        self.assertTrue(self.foreign.is_default)


class AddressPermissionTests(CustomerApiTestCase):

    def test_guest_cannot_access_addresses(self):
        self.assertEqual(self.client.get(ADDRESSES_URL).status_code, 401)

    def test_seller_cannot_access_customer_addresses(self):
        address = create_address(self.customer, is_default=True)
        self.authenticate(self.seller)

        self.assertEqual(self.client.get(ADDRESSES_URL).status_code, 403)
        self.assertEqual(self.client.get(address_url(address.id)).status_code, 403)
        self.assertEqual(self.client.post(ADDRESSES_URL, ADDRESS_PAYLOAD, format="json").status_code, 403)
