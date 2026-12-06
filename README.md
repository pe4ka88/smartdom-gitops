# smartdom-gitops

Рабочий публичный репозиторий для ЛР №7 (вариант 35).

- pp/ — код сервиса ules и Dockerfile;
- infra/ — Deployment и Service, за которыми следит Argo CD;
- .github/workflows/ci.yml — тесты, сборка образа в GHCR и бамп тега в infra/.
