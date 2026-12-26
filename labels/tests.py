from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from labels.forms import LabelForm
from labels.models import Label
from statuses.models import Status
from tasks.models import Task

User = get_user_model()


class TestLabelModel(TestCase):
    def test_str_returns_name(self):
        label = Label.objects.create(name="Bug")
        self.assertEqual(str(label), "Bug")

    def test_timestamps_are_set(self):
        before = timezone.now()
        label = Label.objects.create(name="Feature")
        after = timezone.now()

        self.assertIsNotNone(label.created_at)
        self.assertIsNotNone(label.updated_at)
        self.assertGreaterEqual(label.created_at, before)
        self.assertLessEqual(label.created_at, after)
        self.assertGreaterEqual(label.updated_at, label.created_at)

    def test_unique_name_validation(self):
        Label.objects.create(name="Duplicate")
        duplicate = Label(name="Duplicate")

        with self.assertRaises(ValidationError) as context:
            duplicate.full_clean()

        self.assertIn("name", context.exception.message_dict)


class TestLabelForm(TestCase):
    def test_valid_form_saves_label(self):
        form = LabelForm(data={"name": "Bug"})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.save().name, "Bug")

    def test_duplicate_name_is_invalid(self):
        Label.objects.create(name="Bug")
        form = LabelForm(data={"name": "Bug"})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)
        self.assertEqual(Label.objects.count(), 1)

    def test_empty_name_is_invalid(self):
        form = LabelForm(data={"name": ""})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)


class LabelTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="12345",
        )
        self.label = Label.objects.create(name="Bug")
        self.login_url = reverse("login")
        self.labels_url = reverse("labels")
        self.create_url = reverse("labels_create")
        self.update_url = reverse("labels_update", args=[self.label.pk])
        self.delete_url = reverse("labels_delete", args=[self.label.pk])

    def assert_redirect_to_login(self, response, url):
        self.assertRedirects(response, f"{self.login_url}?next={url}")

    def get_message_texts(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]


class AuthenticatedLabelTestCase(LabelTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)


class TestLabelAccess(LabelTestCase):
    def test_get_views_require_login(self):
        urls = [
            self.labels_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assert_redirect_to_login(self.client.get(url), url)

    def test_post_views_require_login(self):
        requests = [
            (self.create_url, {"name": "New"}),
            (self.update_url, {"name": "Renamed"}),
            (self.delete_url, {}),
        ]
        for url, data in requests:
            with self.subTest(url=url):
                self.assert_redirect_to_login(
                    self.client.post(url, data), url
                )

        self.assertEqual(Label.objects.count(), 1)
        self.label.refresh_from_db()
        self.assertEqual(self.label.name, "Bug")


class TestLabelListView(AuthenticatedLabelTestCase):
    def test_shows_labels(self):
        response = self.client.get(self.labels_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "labels/label.html")
        self.assertIn(self.label, response.context["labels"])
        self.assertContains(response, self.label.name)

    def test_shows_empty_message(self):
        self.label.delete()

        response = self.client.get(self.labels_url)

        self.assertContains(response, "Меток пока нет.")


class TestLabelCreateView(AuthenticatedLabelTestCase):
    def test_get_form(self):
        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "labels/form.html")
        self.assertContains(response, "Создать метку")

    def test_create_label(self):
        response = self.client.post(self.create_url, {"name": "Feature"})

        self.assertRedirects(response, self.labels_url)
        self.assertTrue(Label.objects.filter(name="Feature").exists())
        self.assertEqual(
            self.get_message_texts(response), ["Метка успешно создана"]
        )

    def test_create_duplicate_name(self):
        response = self.client.post(
            self.create_url, {"name": self.label.name}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Label.objects.count(), 1)

    def test_create_empty_name(self):
        response = self.client.post(self.create_url, {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Label.objects.count(), 1)


class TestLabelUpdateView(AuthenticatedLabelTestCase):
    def test_get_form(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "labels/form.html")
        self.assertContains(response, "Изменить метку")

    def test_update_label(self):
        response = self.client.post(self.update_url, {"name": "Fixed"})

        self.assertRedirects(response, self.labels_url)
        self.label.refresh_from_db()
        self.assertEqual(self.label.name, "Fixed")
        self.assertEqual(
            self.get_message_texts(response), ["Метка успешно изменена"]
        )

    def test_update_to_duplicate_name(self):
        other = Label.objects.create(name="Other")
        url = reverse("labels_update", args=[other.pk])

        response = self.client.post(url, {"name": self.label.name})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        other.refresh_from_db()
        self.assertEqual(other.name, "Other")

    def test_update_to_empty_name(self):
        response = self.client.post(self.update_url, {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.label.refresh_from_db()
        self.assertEqual(self.label.name, "Bug")


class TestLabelDeleteView(AuthenticatedLabelTestCase):
    def test_get_confirmation(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "labels/delete.html")
        self.assertContains(response, self.label.name)

    def test_delete_label_without_tasks(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.labels_url)
        self.assertFalse(Label.objects.filter(pk=self.label.pk).exists())
        self.assertEqual(
            self.get_message_texts(response), ["Метка успешно удалена"]
        )

    def test_cannot_delete_label_with_tasks(self):
        status = Status.objects.create(name="New")
        task = Task.objects.create(
            name="Task 1", status=status, author=self.user
        )
        task.labels.add(self.label)

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.labels_url)
        self.assertTrue(Label.objects.filter(pk=self.label.pk).exists())
        self.assertEqual(
            self.get_message_texts(response), ["Невозможно удалить метку"]
        )
