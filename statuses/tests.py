from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from statuses.forms import StatusForm
from statuses.models import Status
from tasks.models import Task

User = get_user_model()


class TestStatusModel(TestCase):
    def setUp(self):
        self.status = Status.objects.create(name="New")

    def test_str_returns_name(self):
        self.assertEqual(str(self.status), "New")

    def test_timestamps_are_set(self):
        before = timezone.now()
        status = Status.objects.create(name="Done")
        after = timezone.now()

        self.assertIsNotNone(status.created_at)
        self.assertIsNotNone(status.updated_at)
        self.assertGreaterEqual(status.created_at, before)
        self.assertLessEqual(status.created_at, after)
        self.assertGreaterEqual(status.updated_at, status.created_at)

    def test_unique_name_validation(self):
        duplicate = Status(name=self.status.name)

        with self.assertRaises(ValidationError) as context:
            duplicate.full_clean()

        self.assertIn("name", context.exception.message_dict)

    def test_unique_name_in_db(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Status.objects.create(name=self.status.name)

    def test_empty_name_validation(self):
        status = Status(name="")

        with self.assertRaises(ValidationError) as context:
            status.full_clean()

        self.assertIn("name", context.exception.message_dict)


class TestStatusForm(TestCase):
    def setUp(self):
        self.status = Status.objects.create(name="New")

    def test_valid_form_saves_status(self):
        form = StatusForm(data={"name": "Done"})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.save().name, "Done")

    def test_duplicate_name_is_invalid(self):
        form = StatusForm(data={"name": self.status.name})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)
        self.assertEqual(Status.objects.count(), 1)

    def test_empty_name_is_invalid(self):
        form = StatusForm(data={"name": ""})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)


class StatusTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="12345",
        )
        self.status = Status.objects.create(name="New")
        self.login_url = reverse("login")
        self.statuses_url = reverse("statuses")
        self.create_url = reverse("status_create")
        self.update_url = reverse("status_update", args=[self.status.pk])
        self.delete_url = reverse("status_delete", args=[self.status.pk])

    def assert_redirect_to_login(self, response, url):
        self.assertRedirects(response, f"{self.login_url}?next={url}")

    def get_message_texts(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]


class AuthenticatedStatusTestCase(StatusTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)


class TestStatusAccess(StatusTestCase):
    def test_get_views_require_login(self):
        urls = [
            self.statuses_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assert_redirect_to_login(self.client.get(url), url)

    def test_post_views_require_login(self):
        requests = [
            (self.create_url, {"name": "Created"}),
            (self.update_url, {"name": "Renamed"}),
            (self.delete_url, {}),
        ]
        for url, data in requests:
            with self.subTest(url=url):
                self.assert_redirect_to_login(
                    self.client.post(url, data), url
                )

        self.assertEqual(Status.objects.count(), 1)
        self.status.refresh_from_db()
        self.assertEqual(self.status.name, "New")


class TestStatusListView(AuthenticatedStatusTestCase):
    def test_shows_statuses(self):
        response = self.client.get(self.statuses_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "statuses/status.html")
        self.assertIn(self.status, response.context["statuses"])
        self.assertContains(response, self.status.name)

    def test_shows_empty_message(self):
        self.status.delete()

        response = self.client.get(self.statuses_url)

        self.assertContains(response, "Статусов пока нет.")


class TestStatusCreateView(AuthenticatedStatusTestCase):
    def test_get_form(self):
        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "statuses/form.html")
        self.assertContains(response, "Создать статус")

    def test_create_status(self):
        response = self.client.post(self.create_url, {"name": "Done"})

        self.assertRedirects(response, self.statuses_url)
        self.assertTrue(Status.objects.filter(name="Done").exists())
        self.assertEqual(
            self.get_message_texts(response), ["Статус успешно создан"]
        )

    def test_create_duplicate_name(self):
        response = self.client.post(
            self.create_url, {"name": self.status.name}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Status.objects.count(), 1)

    def test_create_empty_name(self):
        response = self.client.post(self.create_url, {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Status.objects.count(), 1)


class TestStatusUpdateView(AuthenticatedStatusTestCase):
    def test_get_form(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "statuses/form.html")
        self.assertContains(response, "Изменить статус")
        self.assertContains(response, self.status.name)

    def test_update_status(self):
        response = self.client.post(self.update_url, {"name": "In progress"})

        self.assertRedirects(response, self.statuses_url)
        self.status.refresh_from_db()
        self.assertEqual(self.status.name, "In progress")
        self.assertEqual(
            self.get_message_texts(response), ["Статус успешно изменен"]
        )

    def test_update_to_duplicate_name(self):
        other = Status.objects.create(name="Done")
        url = reverse("status_update", args=[other.pk])

        response = self.client.post(url, {"name": self.status.name})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        other.refresh_from_db()
        self.assertEqual(other.name, "Done")

    def test_update_to_empty_name(self):
        response = self.client.post(self.update_url, {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.status.refresh_from_db()
        self.assertEqual(self.status.name, "New")

    def test_update_not_found(self):
        response = self.client.get(reverse("status_update", args=[999999]))

        self.assertEqual(response.status_code, 404)


class TestStatusDeleteView(AuthenticatedStatusTestCase):
    def test_get_confirmation(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "statuses/delete.html")
        self.assertContains(response, self.status.name)

    def test_delete_status_without_tasks(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.statuses_url)
        self.assertFalse(Status.objects.filter(pk=self.status.pk).exists())
        self.assertEqual(
            self.get_message_texts(response), ["Статус успешно удален"]
        )

    def test_cannot_delete_status_with_tasks(self):
        Task.objects.create(
            name="Task with status",
            status=self.status,
            author=self.user,
        )

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.statuses_url)
        self.assertTrue(Status.objects.filter(pk=self.status.pk).exists())
        self.assertEqual(
            self.get_message_texts(response), ["Невозможно удалить статус"]
        )

    def test_delete_not_found(self):
        response = self.client.post(reverse("status_delete", args=[999999]))

        self.assertEqual(response.status_code, 404)
