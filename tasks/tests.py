from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase
from django.urls import reverse

from labels.models import Label
from statuses.models import Status
from tasks.filter import TaskFilter
from tasks.forms import TaskForm
from tasks.models import Task

User = get_user_model()


class TaskTestCase(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username="author",
            password="pass12345",
            first_name="Author",
            last_name="User",
        )
        self.executor = User.objects.create_user(
            username="executor",
            password="pass12345",
            first_name="Exec",
            last_name="Utor",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="pass12345",
            first_name="Other",
            last_name="User",
        )
        self.inactive_user = User.objects.create_user(
            username="inactive",
            password="pass12345",
            is_active=False,
        )

        self.status_new = Status.objects.create(name="New")
        self.status_done = Status.objects.create(name="Done")
        self.label_bug = Label.objects.create(name="Bug")
        self.label_feature = Label.objects.create(name="Feature")

        self.task = Task.objects.create(
            name="Author task",
            description="Task description",
            author=self.author,
            status=self.status_new,
            executor=self.executor,
        )
        self.task.labels.add(self.label_bug)

        self.other_task = Task.objects.create(
            name="Other task",
            description="Other description",
            author=self.other_user,
            status=self.status_done,
            executor=self.author,
        )
        self.other_task.labels.add(self.label_feature)

        self.login_url = reverse("login")
        self.list_url = reverse("tasks")
        self.create_url = reverse("task_create")
        self.detail_url = reverse("task_detail", args=[self.task.pk])
        self.update_url = reverse("task_update", args=[self.task.pk])
        self.delete_url = reverse("task_delete", args=[self.task.pk])
        self.factory = RequestFactory()

    def assert_redirect_to_login(self, response, url):
        self.assertRedirects(response, f"{self.login_url}?next={url}")

    def get_message_texts(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]

    def get_filter(self, data=None, user=None):
        request = self.factory.get(self.list_url, data or {})
        request.user = user or self.author
        return TaskFilter(
            data=data or {},
            queryset=Task.objects.all(),
            request=request,
        )


class TestTaskModel(TaskTestCase):
    def test_task_creation(self):
        task = Task.objects.create(
            name="Task_1",
            description="Testing_task",
            author=self.author,
            status=self.status_new,
        )
        self.assertEqual(task.name, "Task_1")
        self.assertIsNotNone(task.created_at)

    def test_unique_name_constraint(self):
        Task.objects.create(name="Unique Task", status=self.status_new)

        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            Task.objects.create(
                name="Unique Task",
                status=self.status_new,
                author=self.author,
            )

    def test_many_to_many_labels(self):
        task = Task.objects.create(
            name="Labeled Task",
            status=self.status_new,
            author=self.author,
        )
        task.labels.add(self.label_bug)

        self.assertIn(self.label_bug, task.labels.all())
        self.assertEqual(task.labels.count(), 1)

    def test_str(self):
        self.assertEqual(str(self.task), "Author task (New)")

    def test_timestamps_are_set(self):
        self.assertIsNotNone(self.task.created_at)
        self.assertIsNotNone(self.task.updated_at)
        self.assertGreaterEqual(self.task.updated_at, self.task.created_at)

    def test_optional_fields(self):
        task = Task.objects.create(name="Minimal", status=self.status_new)

        self.assertEqual(task.description, "")
        self.assertIsNone(task.author)
        self.assertIsNone(task.executor)
        self.assertEqual(task.labels.count(), 0)

    def test_unique_name_validation(self):
        duplicate = Task(name=self.task.name, status=self.status_new)

        with self.assertRaises(ValidationError) as context:
            duplicate.full_clean()

        self.assertIn("name", context.exception.message_dict)

    def test_author_protected_on_delete(self):
        from django.db.models.deletion import ProtectedError

        with self.assertRaises(ProtectedError):
            self.author.delete()

        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_status_protected_on_delete(self):
        from django.db.models.deletion import ProtectedError

        with self.assertRaises(ProtectedError):
            self.status_new.delete()

        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_executor_set_null_on_delete(self):
        self.executor.delete()
        self.task.refresh_from_db()

        self.assertIsNone(self.task.executor)

    def test_ordering_newest_first(self):
        newest = Task.objects.create(
            name="Newest",
            status=self.status_new,
            author=self.author,
        )

        tasks = list(Task.objects.all())

        self.assertEqual(tasks[0], newest)


class TestTaskFilter(TaskTestCase):
    def test_meta(self):
        self.assertEqual(TaskFilter.Meta.model, Task)
        self.assertEqual(
            TaskFilter.Meta.fields, ["status", "executor", "label"]
        )
        self.assertEqual(
            TaskFilter.base_filters["label"].field_name, "labels"
        )

    def test_filter_by_status(self):
        f = self.get_filter({"status": self.status_new.pk})

        self.assertIn(self.task, f.qs)
        self.assertNotIn(self.other_task, f.qs)

    def test_filter_by_executor(self):
        f = self.get_filter({"executor": self.executor.pk})

        self.assertIn(self.task, f.qs)
        self.assertNotIn(self.other_task, f.qs)

    def test_filter_by_label(self):
        f = self.get_filter({"label": self.label_bug.pk})

        self.assertIn(self.task, f.qs)
        self.assertNotIn(self.other_task, f.qs)

    def test_filter_by_multiple_criteria(self):
        f = self.get_filter(
            {
                "status": self.status_new.pk,
                "executor": self.executor.pk,
                "label": self.label_bug.pk,
            }
        )

        self.assertEqual(list(f.qs), [self.task])

    def test_filter_own_tasks(self):
        f = self.get_filter({"own_tasks": "1"}, user=self.author)

        self.assertIn(self.task, f.qs)
        self.assertNotIn(self.other_task, f.qs)

    def test_own_tasks_false_returns_all(self):
        f = self.get_filter({}, user=self.author)

        self.assertEqual(set(f.qs), set(Task.objects.all()))

    def test_empty_filter_returns_all(self):
        f = self.get_filter({})

        self.assertEqual(f.qs.count(), Task.objects.count())

    def test_invalid_filter_value(self):
        f = self.get_filter({"status": 999999})

        self.assertFalse(f.is_valid())
        self.assertEqual(f.qs.count(), Task.objects.count())


class TestTaskForm(TaskTestCase):
    def test_valid_minimal_form(self):
        form = TaskForm(
            data={"name": "Form task", "status": self.status_new.pk}
        )

        self.assertTrue(form.is_valid())
        task = form.save()
        self.assertEqual(task.name, "Form task")
        self.assertIsNone(task.executor)
        self.assertEqual(task.labels.count(), 0)

    def test_valid_full_form(self):
        form = TaskForm(
            data={
                "name": "Full task",
                "description": "Desc",
                "status": self.status_new.pk,
                "executor": self.executor.pk,
                "labels": [self.label_bug.pk, self.label_feature.pk],
            }
        )

        self.assertTrue(form.is_valid())
        task = form.save()
        self.assertEqual(task.description, "Desc")
        self.assertEqual(task.executor, self.executor)
        self.assertEqual(task.labels.count(), 2)

    def test_name_required(self):
        form = TaskForm(data={"name": "", "status": self.status_new.pk})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_status_required(self):
        form = TaskForm(data={"name": "No status"})

        self.assertFalse(form.is_valid())
        self.assertIn("status", form.errors)

    def test_duplicate_name_invalid(self):
        form = TaskForm(
            data={"name": self.task.name, "status": self.status_new.pk}
        )

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_executor_queryset_only_active_users(self):
        form = TaskForm()

        queryset = form.fields["executor"].queryset
        self.assertIn(self.executor, queryset)
        self.assertNotIn(self.inactive_user, queryset)

    def test_executor_label_from_instance(self):
        form = TaskForm()
        no_name = User.objects.create_user(
            username="noname", password="pass12345"
        )

        self.assertEqual(
            form.fields["executor"].label_from_instance(self.executor),
            "Exec Utor",
        )
        self.assertEqual(
            form.fields["executor"].label_from_instance(no_name),
            "noname",
        )

    def test_executor_can_be_empty(self):
        form = TaskForm(
            data={
                "name": "No executor",
                "status": self.status_new.pk,
                "executor": "",
            }
        )

        self.assertTrue(form.is_valid())


class TestTaskAccess(TaskTestCase):
    def test_get_views_require_login(self):
        urls = [
            self.list_url,
            self.detail_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assert_redirect_to_login(self.client.get(url), url)

    def test_post_views_require_login(self):
        requests = [
            (self.create_url, {"name": "X", "status": self.status_new.pk}),
            (self.update_url, {"name": "Y", "status": self.status_new.pk}),
            (self.delete_url, {}),
        ]
        for url, data in requests:
            with self.subTest(url=url):
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(
                    Task.objects.filter(pk=self.task.pk).exists()
                )

        self.assertFalse(Task.objects.filter(name="X").exists())


class TestTaskListView(TaskTestCase):
    def test_shows_tasks(self):
        self.client.force_login(self.author)
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/list.html")
        self.assertIn(self.task, response.context["tasks"])
        self.assertIn("filter", response.context)
        self.assertIsInstance(response.context["filter"], TaskFilter)
        self.assertContains(response, self.task.name)

    def test_empty_list(self):
        Task.objects.all().delete()
        self.client.force_login(self.author)

        response = self.client.get(self.list_url)

        self.assertContains(response, "Задач пока нет.")

    def test_filter_by_status(self):
        self.client.force_login(self.author)

        response = self.client.get(
            self.list_url, {"status": self.status_new.pk}
        )

        tasks = list(response.context["tasks"])
        self.assertIn(self.task, tasks)
        self.assertNotIn(self.other_task, tasks)

    def test_filter_by_executor(self):
        self.client.force_login(self.author)

        response = self.client.get(
            self.list_url, {"executor": self.executor.pk}
        )

        tasks = list(response.context["tasks"])
        self.assertIn(self.task, tasks)
        self.assertNotIn(self.other_task, tasks)

    def test_filter_by_label(self):
        self.client.force_login(self.author)

        response = self.client.get(
            self.list_url, {"label": self.label_bug.pk}
        )

        tasks = list(response.context["tasks"])
        self.assertIn(self.task, tasks)
        self.assertNotIn(self.other_task, tasks)

    def test_filter_own_tasks(self):
        self.client.force_login(self.author)

        response = self.client.get(self.list_url, {"own_tasks": "1"})

        tasks = list(response.context["tasks"])
        self.assertEqual(tasks, [self.task])

    def test_combined_filter(self):
        self.client.force_login(self.author)
        extra = Task.objects.create(
            name="Author done",
            status=self.status_done,
            author=self.author,
            executor=self.executor,
        )

        response = self.client.get(
            self.list_url,
            {"status": self.status_done.pk, "own_tasks": "1"},
        )

        tasks = list(response.context["tasks"])
        self.assertEqual(tasks, [extra])


class TestTaskDetailView(TaskTestCase):
    def test_detail_view(self):
        self.client.force_login(self.author)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/detail.html")
        self.assertEqual(response.context["task"], self.task)
        self.assertContains(response, self.task.name)
        self.assertContains(response, self.task.description)
        self.assertContains(response, self.status_new.name)
        self.assertContains(response, self.label_bug.name)

    def test_detail_without_optional_fields(self):
        task = Task.objects.create(name="Plain", status=self.status_new)
        self.client.force_login(self.author)

        response = self.client.get(reverse("task_detail", args=[task.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Plain")

    def test_detail_not_found(self):
        self.client.force_login(self.author)

        response = self.client.get(reverse("task_detail", args=[999999]))

        self.assertEqual(response.status_code, 404)


class TestTaskCreateView(TaskTestCase):
    def test_get_form(self):
        self.client.force_login(self.author)

        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/form.html")
        self.assertContains(response, "Создать задачу")

    def test_create_task(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.create_url,
            {
                "name": "Created task",
                "description": "Created desc",
                "status": self.status_new.pk,
                "executor": self.executor.pk,
                "labels": [self.label_bug.pk, self.label_feature.pk],
            },
        )

        self.assertRedirects(response, self.list_url)
        task = Task.objects.get(name="Created task")
        self.assertEqual(task.author, self.author)
        self.assertEqual(task.executor, self.executor)
        self.assertEqual(task.labels.count(), 2)
        self.assertEqual(
            self.get_message_texts(response),
            ["Задача успешно создана"],
        )

    def test_create_sets_author_from_request(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            self.create_url,
            {"name": "Authored by other", "status": self.status_new.pk},
        )

        self.assertRedirects(response, self.list_url)
        task = Task.objects.get(name="Authored by other")
        self.assertEqual(task.author, self.other_user)

    def test_create_invalid(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.create_url, {"name": "", "status": self.status_new.pk}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Task.objects.count(), 2)

    def test_create_duplicate_name(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.create_url,
            {"name": self.task.name, "status": self.status_new.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)


class TestTaskUpdateView(TaskTestCase):
    def test_get_form(self):
        self.client.force_login(self.author)

        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/form.html")
        self.assertContains(response, "Изменить задачу")
        self.assertContains(response, self.task.name)

    def test_update_task(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.update_url,
            {
                "name": "Updated task",
                "description": "Updated desc",
                "status": self.status_done.pk,
                "executor": self.other_user.pk,
                "labels": [self.label_feature.pk],
            },
        )

        self.assertRedirects(response, self.list_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.name, "Updated task")
        self.assertEqual(self.task.description, "Updated desc")
        self.assertEqual(self.task.status, self.status_done)
        self.assertEqual(self.task.executor, self.other_user)
        self.assertEqual(list(self.task.labels.all()), [self.label_feature])
        self.assertEqual(
            self.get_message_texts(response),
            ["Задача успешно изменена"],
        )

    def test_update_does_not_change_author(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            self.update_url,
            {
                "name": "Changed by other",
                "description": "x",
                "status": self.status_new.pk,
            },
        )

        self.assertRedirects(response, self.list_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.name, "Changed by other")
        self.assertEqual(self.task.author, self.author)

    def test_update_can_clear_optional_fields(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.update_url,
            {
                "name": "Cleared",
                "description": "",
                "status": self.status_new.pk,
                "executor": "",
                "labels": [],
            },
        )

        self.assertRedirects(response, self.list_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.description, "")
        self.assertIsNone(self.task.executor)
        self.assertEqual(self.task.labels.count(), 0)

    def test_update_invalid(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.update_url,
            {"name": "", "status": self.status_new.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.task.refresh_from_db()
        self.assertEqual(self.task.name, "Author task")

    def test_update_not_found(self):
        self.client.force_login(self.author)

        response = self.client.get(reverse("task_update", args=[999999]))

        self.assertEqual(response.status_code, 404)


class TestTaskDeleteView(TaskTestCase):
    def test_get_confirmation(self):
        self.client.force_login(self.author)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/delete.html")
        self.assertContains(response, self.task.name)

    def test_delete_by_author(self):
        self.client.force_login(self.author)

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(
            self.get_message_texts(response),
            ["Задача успешно удалена"],
        )

    def test_delete_by_non_author_forbidden(self):
        self.client.force_login(self.other_user)

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(
            self.get_message_texts(response),
            ["Задачу может удалить только ее автор"],
        )

    def test_delete_get_by_non_author_forbidden(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_delete_not_found(self):
        self.client.force_login(self.author)

        response = self.client.post(reverse("task_delete", args=[999999]))

        self.assertEqual(response.status_code, 404)
