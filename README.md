### Hexlet tests and linter status:
[![Actions Status](https://github.com/Egorov-Andrey/python-project-52/actions/workflows/hexlet-check.yml/badge.svg)](https://github.com/Egorov-Andrey/python-project-52/actions)
[![Quality gate status](https://sonarcloud.io/api/project_badges/measure?project=Egorov-Andrey_python-project-52&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=Egorov-Andrey_python-project-52)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=Egorov-Andrey_python-project-52&metric=coverage)](https://sonarcloud.io/summary/new_code?id=Egorov-Andrey_python-project-52)


### Deploy python-project-52:
https://python-project-52-1tkq.onrender.com

### Description task manager

Task Manager is a task management system similar to Redmine. 
It allows you to create tasks, assign assignees, change task statuses, tag them,
and filter the list by any of these attributes. Registration and authentication
are required to use the system:
a guest can only see the main page and the list of users.

### Setup

```bash
make build
make setup
```

### run (local)

```bash
make runserver

```

### run (gunicorn)

```bash
make render-start

```