from django.db import IntegrityError, transaction
from rest_framework import status

from src.coupons_app.models import Coupon, DiscountType
from src.inventory_app.tests.helpers import MY_INVENTORY_URL, create_stocked_product
from src.products_app.models import Category
from src.products_app.tests.helpers import (
    ADMIN_CATEGORIES_URL,
    ADMIN_CATEGORY_TREE_URL,
    ADMIN_PRODUCTS_URL,
    CATEGORIES_URL,
    MY_PRODUCTS_URL,
    PRODUCTS_URL,
    ProductApiTestCase,
    admin_category_products_move_url,
    admin_category_url,
    category_detail_url,
    category_products_url,
    create_category,
    create_product,
    my_product_url,
    product_detail_url,
    product_payload,
)


class CategoryHierarchyTestCase(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.men = create_category(name="Men")
        self.clothing = create_category(name="Clothing", parent=self.men)
        self.shirts = create_category(name="Shirts", parent=self.clothing)
        self.trousers = create_category(name="Trousers", parent=self.clothing)

    def create(self, **fields):
        return self.client.post(ADMIN_CATEGORIES_URL, fields, format="json")

    def patch(self, category, **fields):
        return self.client.patch(admin_category_url(category.id), fields, format="json")

    def public_names(self, **filters):
        response = self.client.get(CATEGORIES_URL, filters)
        return [category["name"] for category in response.data["data"]["categories"]]


class AdminCategoryHierarchyTests(CategoryHierarchyTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.admin)

    def test_admin_creates_main_sub_and_third_level_categories(self):
        main = self.create(name="Women").data["data"]["category"]
        sub = self.create(name="Clothing", parent=main["id"]).data["data"]["category"]
        third = self.create(name="Sarees", parent=sub["id"])

        self.assertEqual(third.status_code, status.HTTP_201_CREATED)
        data = third.data["data"]["category"]
        self.assertEqual((main["level"], sub["level"], data["level"]), (1, 2, 3))
        self.assertEqual((main["parent"], sub["parent"], data["parent"]), (None, main["id"], sub["id"]))
        self.assertEqual([step["name"] for step in data["path"]], ["Women", "Clothing", "Sarees"])
        self.assertTrue(data["is_leaf"])

    def test_fourth_level_is_rejected(self):
        response = self.create(name="Formal", parent=self.shirts.id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("3 levels", response.data["errors"]["parent"][0])
        self.assertFalse(Category.objects.filter(name="Formal").exists())

    def test_unknown_parent_is_rejected(self):
        response = self.create(name="Formal", parent=9999)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent", response.data["errors"])

    def test_same_name_is_allowed_under_different_parents_with_unique_slugs(self):
        women = create_category(name="Women")

        allowed = self.create(name="Clothing", parent=women.id)
        repeated = self.create(name="CLOTHING", parent=self.men.id)

        self.assertEqual(allowed.status_code, status.HTTP_201_CREATED)
        self.assertEqual(allowed.data["data"]["category"]["slug"], "clothing-2")
        self.assertEqual(repeated.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("name", repeated.data["errors"])

    def test_bulk_create_accepts_parents_and_checks_names_per_parent(self):
        women = create_category(name="Women")
        url = f"{ADMIN_CATEGORIES_URL}bulk/"

        created = self.client.post(
            url,
            {"categories": [{"name": "Clothing", "parent": women.id}, {"name": "Shoes", "parent": women.id}]},
            format="json",
        )
        repeated = self.client.post(
            url, {"categories": [{"name": "clothing", "parent": self.men.id}]}, format="json"
        )

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(women.children.count(), 2)
        self.assertEqual(repeated.status_code, status.HTTP_409_CONFLICT)

    def test_rename_and_move_keep_the_slug(self):
        women = create_category(name="Women")

        response = self.patch(self.shirts, name="Tops", parent=women.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]["category"]
        self.assertEqual((data["slug"], data["level"]), ("shirts", 2))
        self.assertEqual([step["name"] for step in data["path"]], ["Women", "Tops"])

    def test_subcategory_becomes_main_category(self):
        response = self.patch(self.clothing, parent=None)

        self.assertEqual(response.data["data"]["category"]["level"], 1)
        self.shirts.refresh_from_db()
        self.assertEqual(self.shirts.level, 2)

    def test_category_cannot_be_placed_under_itself_or_its_descendants(self):
        for parent in (self.men, self.clothing, self.shirts):
            with self.subTest(parent=parent.name):
                response = self.patch(self.men, parent=parent.id)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("parent", response.data["errors"])
        self.men.refresh_from_db()
        self.assertIsNone(self.men.parent_id)

    def test_database_rejects_a_category_that_is_its_own_parent(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Category.objects.filter(pk=self.men.id).update(parent_id=self.men.id)

    def test_move_that_makes_the_subtree_too_deep_is_rejected(self):
        women = create_category(name="Women")
        women_clothing = create_category(name="Clothing", parent=women, slug="women-clothing")

        whole_tree = self.patch(self.men, parent=women.id)
        subtree = self.patch(self.clothing, parent=women_clothing.id)
        allowed = self.patch(self.clothing, parent=create_category(name="Kids").id)

        self.assertEqual(whole_tree.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(subtree.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)

    def test_move_to_a_parent_that_already_has_the_name_is_rejected(self):
        women = create_category(name="Women")
        create_category(name="clothing", parent=women, slug="women-clothing")

        response = self.patch(self.clothing, parent=women.id)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("name", response.data["errors"])

    def test_category_with_products_cannot_become_a_parent(self):
        create_product(self.shop, self.shirts, sku="S-1", name="Oxford Shirt")
        create_product(self.shop, self.category, sku="S-2", name="Silk Saree")

        created = self.create(name="Silk", parent=self.category.id)
        moved = self.patch(self.trousers, parent=self.category.id)

        for response in (created, moved):
            self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
            self.assertIn(f"Silk Saree (S-2, {self.shop.name})", response.data["message"])
            self.assertEqual(len(response.data["errors"]["products"]), 1)
            self.assertNotIn("Oxford Shirt", response.data["message"])

    def test_tree_lists_parents_before_children_with_counts(self):
        create_product(self.shop, self.shirts, sku="S-1")
        create_product(self.shop, self.trousers, sku="T-1", is_active=False)

        with self.assertNumQueries(2):
            response = self.client.get(ADMIN_CATEGORY_TREE_URL)

        categories = response.data["data"]["categories"]
        self.assertEqual(
            [(c["name"], c["level"], c["product_count"], c["available_product_count"]) for c in categories],
            [("Men", 1, 2, 1), ("Clothing", 2, 2, 1), ("Shirts", 3, 1, 1), ("Trousers", 3, 1, 0), ("Sarees", 1, 0, 0)],
        )
        self.assertEqual(categories[1]["child_count"], 2)

    def test_list_filters_by_search_level_parent_and_status(self):
        Category.objects.filter(pk=self.trousers.id).update(is_active=False)
        cases = (
            ({"search": "SHIR"}, ["Shirts"]),
            ({"level": 1}, ["Men", "Sarees"]),
            ({"level": 2}, ["Clothing"]),
            ({"level": 3}, ["Shirts", "Trousers"]),
            ({"parent": self.clothing.id, "is_active": "true"}, ["Shirts"]),
        )
        for filters, expected in cases:
            with self.subTest(filters=filters):
                response = self.client.get(ADMIN_CATEGORIES_URL, filters)
                self.assertEqual([c["name"] for c in response.data["data"]["results"]], expected)
        self.assertEqual(self.client.get(ADMIN_CATEGORIES_URL, {"level": 4}).status_code, 400)

    def test_admin_product_filter_includes_descendants(self):
        shirt = create_product(self.shop, self.shirts, sku="S-1")
        create_product(self.shop, self.category, sku="X-1")

        response = self.client.get(ADMIN_PRODUCTS_URL, {"category": self.men.id})

        self.assertEqual([p["id"] for p in response.data["data"]["results"]], [shirt.id])

    def test_empty_category_is_deleted(self):
        response = self.client.delete(admin_category_url(self.shirts.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Category.objects.filter(pk=self.shirts.id).exists())
        self.assertEqual(self.client.delete(admin_category_url(self.shirts.id)).status_code, 404)

    def test_categories_in_use_are_not_deleted_and_the_reason_is_given(self):
        create_product(self.shop, self.shirts, sku="S-1", is_active=False)
        coupon = Coupon.objects.create(code="PANTS10", discount_type=DiscountType.PERCENTAGE, discount_value=10)
        coupon.categories.add(self.trousers)
        cases = ((self.clothing, "2 subcategories"), (self.shirts, "1 product"), (self.trousers, "PANTS10"))
        for category, reason in cases:
            with self.subTest(category=category.name):
                detail = self.client.get(admin_category_url(category.id))
                response = self.client.delete(admin_category_url(category.id))

                self.assertIn(reason, detail.data["data"]["category"]["deletion_blockers"][0])
                self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
                self.assertIn(reason, response.data["message"])
                self.assertTrue(Category.objects.filter(pk=category.id).exists())
        self.assertEqual(coupon.categories.count(), 1)

    def test_deactivating_a_parent_keeps_children_records_unchanged(self):
        response = self.patch(self.men, is_active=False)

        self.assertFalse(response.data["data"]["category"]["is_visible"])
        shirts = self.client.get(admin_category_url(self.shirts.id)).data["data"]["category"]
        self.assertTrue(shirts["is_active"])
        self.assertFalse(shirts["is_visible"])

    def test_only_admins_manage_the_hierarchy(self):
        users = ((None, 401), (self.seller, 403), (self.customer, 403))
        for user, expected in users:
            with self.subTest(user=user):
                self.client.force_authenticate(user=user)
                self.client.credentials()
                if user:
                    self.authenticate(user)
                responses = (
                    self.client.get(ADMIN_CATEGORY_TREE_URL),
                    self.create(name="Formal", parent=self.clothing.id),
                    self.patch(self.shirts, parent=None),
                    self.client.delete(admin_category_url(self.shirts.id)),
                    self.client.post(
                        admin_category_products_move_url(self.shirts.id), {"category": self.trousers.id}, format="json"
                    ),
                )
                self.assertEqual([response.status_code for response in responses], [expected] * 5)
        self.assertTrue(Category.objects.filter(pk=self.shirts.id, parent=self.clothing).exists())


class CategoryProductMoveTests(CategoryHierarchyTestCase):

    def setUp(self):
        super().setUp()
        self.first = create_product(self.shop, self.shirts, sku="S-1")
        self.second = create_product(self.other_shop, self.shirts, sku="S-2", is_active=False)
        self.authenticate(self.admin)

    def move(self, source, **fields):
        return self.client.post(admin_category_products_move_url(source.id), fields, format="json")

    def test_moves_every_product_and_unblocks_deletion(self):
        silk = create_category(name="Silk", parent=self.category)

        response = self.move(self.shirts, category=silk.id)

        self.assertEqual(response.data["data"]["moved"], 2)
        self.assertEqual(silk.products.count(), 2)
        self.assertEqual(self.client.delete(admin_category_url(self.shirts.id)).status_code, 200)

    def test_moves_selected_products_only(self):
        response = self.move(self.shirts, category=self.trousers.id, products=[self.second.id])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(self.trousers.products.all()), [self.second])
        self.assertEqual(list(self.shirts.products.all()), [self.first])

    def test_invalid_moves_change_nothing(self):
        outsider = create_product(self.shop, self.category, sku="X-1")
        hidden = create_category(name="Hidden", is_active=False)
        cases = (
            ({"category": self.shirts.id}, "category"),
            ({"category": self.clothing.id}, "category"),
            ({"category": hidden.id}, "category"),
            ({"category": self.trousers.id, "products": [self.first.id, outsider.id]}, "products"),
            ({"category": self.trousers.id, "products": []}, "products"),
        )
        for fields, field in cases:
            with self.subTest(fields=fields):
                response = self.move(self.shirts, **fields)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data["errors"])
        self.assertEqual(self.shirts.products.count(), 2)


class LeafCategoryAssignmentTests(CategoryHierarchyTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)

    def create_in(self, category, **overrides):
        return self.client.post(PRODUCTS_URL, product_payload(category, **overrides), format="json")

    def test_product_is_created_in_a_leaf_category(self):
        response = self.create_in(self.shirts)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        path = response.data["data"]["product"]["category"]["path"]
        self.assertEqual([step["name"] for step in path], ["Men", "Clothing", "Shirts"])

    def test_parent_categories_are_rejected_on_create_and_update(self):
        product = create_product(self.shop, self.shirts)
        for category in (self.men, self.clothing):
            with self.subTest(category=category.name):
                created = self.create_in(category)
                updated = self.client.patch(my_product_url(product.id), {"category": category.id}, format="json")

                for response in (created, updated):
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("subcategories", response.data["errors"]["category"][0])
        product.refresh_from_db()
        self.assertEqual(product.category_id, self.shirts.id)

    def test_parent_with_only_inactive_children_is_still_not_selectable(self):
        Category.objects.filter(parent=self.clothing).update(is_active=False)

        self.assertEqual(self.create_in(self.clothing).status_code, status.HTTP_400_BAD_REQUEST)

    def test_leaf_under_an_inactive_parent_is_rejected(self):
        product = create_product(self.shop, self.category)
        Category.objects.filter(pk=self.men.id).update(is_active=False)

        created = self.create_in(self.shirts)
        updated = self.client.patch(my_product_url(product.id), {"category": self.shirts.id}, format="json")

        self.assertEqual(created.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(updated.status_code, status.HTTP_400_BAD_REQUEST)

    def test_existing_product_stays_editable_when_its_category_is_hidden(self):
        product = create_product(self.shop, self.shirts)
        Category.objects.filter(pk=self.men.id).update(is_active=False)

        response = self.client.patch(
            my_product_url(product.id), {"name": "Renamed", "category": self.shirts.id}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        product.refresh_from_db()
        self.assertEqual((product.name, product.category_id), ("Renamed", self.shirts.id))

    def test_seller_gets_active_leaf_categories_only(self):
        kids = create_category(name="Kids", is_active=False)
        create_category(name="Toys", parent=kids)
        Category.objects.filter(pk=self.trousers.id).update(is_active=False)

        self.assertEqual(self.public_names(is_leaf="true"), ["Shirts", "Sarees"])

    def test_seller_product_and_inventory_filters_include_descendants(self):
        shirt = create_stocked_product(self.shop, self.shirts)
        create_stocked_product(self.shop, self.category, sku="X-1")

        products = self.client.get(MY_PRODUCTS_URL, {"category": self.men.id})
        inventory = self.client.get(MY_INVENTORY_URL, {"category": self.men.id})

        self.assertEqual([item["id"] for item in products.data["data"]["results"]], [shirt.id])
        self.assertEqual([item["product"]["id"] for item in inventory.data["data"]["results"]], [shirt.id])


class CustomerCategoryTests(CategoryHierarchyTestCase):

    def setUp(self):
        super().setUp()
        self.shirt = create_product(self.shop, self.shirts, sku="S-1", name="Oxford Shirt", price=900)
        self.pants = create_product(self.shop, self.trousers, sku="T-1", name="Chinos", price=1500)
        self.saree = create_product(self.shop, self.category, sku="X-1", name="Silk Saree", price=3000)

    def product_ids(self, url=PRODUCTS_URL, **filters):
        response = self.client.get(url, filters)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {product["id"] for product in response.data["data"]["results"]}

    def test_hierarchy_is_listed_in_tree_order_with_one_query(self):
        with self.assertNumQueries(1):
            response = self.client.get(CATEGORIES_URL)

        categories = response.data["data"]["categories"]
        self.assertEqual(
            [(c["name"], c["level"], c["is_leaf"]) for c in categories],
            [
                ("Men", 1, False),
                ("Clothing", 2, False),
                ("Shirts", 3, True),
                ("Trousers", 3, True),
                ("Sarees", 1, True),
            ],
        )

    def test_main_categories_and_children_can_be_requested(self):
        self.assertEqual(self.public_names(level=1), ["Men", "Sarees"])
        self.assertEqual(self.public_names(parent=self.clothing.id), ["Shirts", "Trousers"])

    def test_inactive_parent_hides_its_whole_branch(self):
        Category.objects.filter(pk=self.men.id).update(is_active=False)

        self.assertEqual(self.public_names(), ["Sarees"])
        self.assertEqual(self.product_ids(), {self.saree.id})
        self.assertEqual(self.product_ids(category=self.shirts.id), set())
        self.assertEqual(self.client.get(product_detail_url(self.shirt.slug)).status_code, 404)
        self.assertEqual(self.client.get(category_detail_url("shirts")).status_code, 404)
        self.assertEqual(self.client.get(category_products_url("shirts")).status_code, 404)

    def test_inactive_leaf_hides_only_its_products(self):
        Category.objects.filter(pk=self.trousers.id).update(is_active=False)

        self.assertEqual(self.product_ids(category=self.men.id), {self.shirt.id})

    def test_details_include_breadcrumbs_and_visible_children(self):
        Category.objects.filter(pk=self.trousers.id).update(is_active=False)

        response = self.client.get(category_detail_url("clothing"))

        category = response.data["data"]["category"]
        self.assertEqual([step["slug"] for step in category["path"]], ["men", "clothing"])
        self.assertEqual([child["name"] for child in category["children"]], ["Shirts"])
        self.assertNotIn("is_active", category)

    def test_each_level_filters_its_descendants(self):
        both = {self.shirt.id, self.pants.id}

        self.assertEqual(self.product_ids(category=self.men.id), both)
        self.assertEqual(self.product_ids(category_products_url("clothing")), both)
        self.assertEqual(self.product_ids(category_products_url("shirts")), {self.shirt.id})

    def test_category_filter_combines_with_other_filters(self):
        create_product(self.shop, self.shirts, sku="S-2", name="Hidden Shirt", is_active=False)

        self.assertEqual(self.product_ids(category=self.men.id, search="shirt"), {self.shirt.id})
        self.assertEqual(self.product_ids(category=self.men.id, min_price=1000), {self.pants.id})
        ordered = self.client.get(category_products_url("men"), {"ordering": "-price", "page_size": 1})
        self.assertEqual(ordered.data["data"]["count"], 2)
        self.assertEqual(ordered.data["data"]["results"][0]["id"], self.pants.id)

    def test_product_list_does_not_query_per_category(self):
        with self.assertNumQueries(3):
            self.client.get(PRODUCTS_URL, {"category": self.men.id})
