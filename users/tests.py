from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="12345",
            first_name="Test",
            last_name="User",
        )
        self.other_user = User.objects.create_user(
            username="otheruser",
            password="12345",
            first_name="Other",
            last_name="User",
        )
        self.login_url = reverse("login")
        self.logout_url = reverse("logout")
        self.users_url = reverse("users")
        self.create_url = reverse("user_create")
        self.update_url = reverse("user_update", args=[self.user.pk])
        self.delete_url = reverse("user_delete", args=[self.user.pk])
        self.other_update_url = reverse(
            "user_update", args=[self.other_user.pk]
        )
        self.other_delete_url = reverse(
            "user_delete", args=[self.other_user.pk]
        )

    def assert_redirect_to_login(self, response, url):
        self.assertRedirects(response, f"{self.login_url}?next={url}")

    def get_message_texts(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]


class TestLoginView(UserTestCase):
    def test_get_login_page(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/login.html")

    def test_successful_login(self):
        credentials = {"username": "testuser", "password": "12345"}
        response = self.client.post(self.login_url, credentials)

        self.assertRedirects(response, reverse("main"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(
            self.get_message_texts(response), ["Вы залогинены"]
        )

    def test_login_with_wrong_password(self):
        credentials = {"username": "testuser", "password": "wrong_password123"}
        response = self.client.post(self.login_url, credentials)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/login.html")
        self.assertTrue(response.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_authenticated_user_redirected_from_login(self):
        self.client.force_login(self.user)

        response = self.client.get(self.login_url)

        self.assertRedirects(response, reverse("main"))


class TestLogoutView(UserTestCase):
    def test_logout_post_redirects_and_shows_message(self):
        self.client.force_login(self.user)

        response = self.client.post(self.logout_url)

        self.assertRedirects(response, self.login_url)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(
            self.get_message_texts(response), ["Вы разлогинены"]
        )

    def test_logout_get_not_allowed(self):
        self.client.force_login(self.user)

        response = self.client.get(self.logout_url)

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class TestUserCreateView(UserTestCase):
    def test_get_registration_form(self):
        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/register.html")

    def test_register_user(self):
        data = {
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "password1": "GoodPass99",
            "password2": "GoodPass99",
        }
        response = self.client.post(self.create_url, data)

        self.assertRedirects(response, self.login_url)
        self.assertTrue(User.objects.filter(username="newuser").exists())
        user = User.objects.get(username="newuser")
        self.assertEqual(user.first_name, "New")
        self.assertEqual(user.last_name, "User")
        self.assertTrue(user.check_password("GoodPass99"))
        self.assertEqual(
            self.get_message_texts(response),
            ["Пользователь успешно зарегистрирован"],
        )

    def test_register_duplicate_username(self):
        data = {
            "username": "testuser",
            "first_name": "Another",
            "last_name": "User",
            "password1": "pass123",
            "password2": "pass123",
        }
        response = self.client.post(self.create_url, data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("username", response.context["form"].errors)
        self.assertEqual(User.objects.filter(username="testuser").count(), 1)

    def test_register_password_mismatch(self):
        data = {
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "password1": "pass123",
            "password2": "pass456",
        }
        response = self.client.post(self.create_url, data)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="newuser").exists())


class TestUserListView(UserTestCase):
    def test_list_available_for_anonymous(self):
        response = self.client.get(self.users_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/list.html")
        self.assertIn(self.user, response.context["users"])
        self.assertIn(self.other_user, response.context["users"])
        self.assertContains(response, self.user.username)


class TestUserUpdateView(UserTestCase):
    def test_get_requires_login(self):
        response = self.client.get(self.update_url)

        self.assert_redirect_to_login(response, self.update_url)

    def test_post_requires_login(self):
        response = self.client.post(
            self.update_url,
            {
                "username": "changed",
                "first_name": "Changed",
                "last_name": "Name",
                "password1": "newpass",
                "password2": "newpass",
            },
        )

        self.assert_redirect_to_login(response, self.update_url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "testuser")

    def test_get_update_form_for_owner(self):
        self.client.force_login(self.user)

        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/update.html")

    def test_update_own_profile(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.update_url,
            {
                "username": "updateduser",
                "first_name": "Updated",
                "last_name": "Name",
                "password1": "newpass123",
                "password2": "newpass123",
            },
        )

        self.assertRedirects(response, self.users_url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "updateduser")
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.user.last_name, "Name")
        self.assertTrue(self.user.check_password("newpass123"))
        self.assertEqual(
            self.get_message_texts(response),
            ["Пользователь успешно изменен"],
        )

    def test_cannot_update_other_user(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.other_update_url,
            {
                "username": "hacked",
                "first_name": "Hack",
                "last_name": "Ed",
                "password1": "newpass123",
                "password2": "newpass123",
            },
        )

        self.assertRedirects(response, reverse("main"))
        self.other_user.refresh_from_db()
        self.assertEqual(self.other_user.username, "otheruser")
        self.assertTrue(self.other_user.check_password("12345"))
        self.assertEqual(
            self.get_message_texts(response),
            ["У вас нет прав для изменения"],
        )

    def test_update_password_mismatch(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.update_url,
            {
                "username": "updateduser",
                "first_name": "Updated",
                "last_name": "Name",
                "password1": "newpass123",
                "password2": "different",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "testuser")
        self.assertTrue(self.user.check_password("12345"))


class TestUserDeleteView(UserTestCase):
    def test_get_requires_login(self):
        response = self.client.get(self.delete_url)

        self.assertRedirects(
            response, f"{self.login_url}?next={self.delete_url}"
        )

    def test_post_requires_login(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(
            response, f"{self.login_url}?next={self.delete_url}"
        )
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_get_delete_confirmation(self):
        self.client.force_login(self.user)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/delete.html")
        self.assertContains(response, self.user.username)

    def test_delete_own_account(self):
        self.client.force_login(self.user)

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.users_url)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(
            self.get_message_texts(response),
            ["Пользователь успешно удален"],
        )

    def test_cannot_delete_other_user(self):
        self.client.force_login(self.user)

        response = self.client.post(self.other_delete_url)

        self.assertRedirects(response, self.users_url)
        self.assertTrue(User.objects.filter(pk=self.other_user.pk).exists())
        self.assertEqual(
            self.get_message_texts(response),
            ["Вы можете удалить только свой аккаунт"],
        )

    def test_delete_confirmation_shows_target_user(self):
        self.client.force_login(self.user)

        response = self.client.get(self.other_delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.other_user.username)
