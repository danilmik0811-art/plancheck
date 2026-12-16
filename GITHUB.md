# Как загрузить проект на GitHub

GitHub хранит код и историю изменений. Это не хостинг Django: GitHub Pages не запускает Python-сервер. На защите сайт проще открыть локально.

## Вариант через GitHub Desktop (Windows/macOS)

1. Зарегистрируйтесь/войдите на https://github.com/. Скачайте https://desktop.github.com/ и войдите в свой аккаунт. Распакуйте проект, не загружайте ZIP как единственный файл.
2. Откройте терминал PyCharm в корне проекта. Если Git ещё не инициализирован, установите Git (https://git-scm.com/) и выполните `git init -b main`. При необходимости укажите свои имя и email командами `git config user.name "Имя"`, `git config user.email "ваш email"`.
3. В Desktop: File → Add local repository → выберите папку `plancheck`. Проверьте перечень изменений. В поле Summary напишите `Initial PlanCheck project`, нажмите Commit to main, затем Publish repository. Имя можно оставить `plancheck`. Видимость выберите по требованиям преподавателя. Для закрытого репозитория не снимайте Keep this code private.
4. Откройте созданный репозиторий на сайте. Settings → Collaborators → Add people. Введите GitHub-логины двух остальных участников; они должны принять приглашения. Уточните, нужен ли доступ преподавателя.

## Вариант через Git (без Desktop)

Создайте на https://github.com/new пустой репозиторий `plancheck` (не добавляйте README, .gitignore или license автоматически). В корне распакованного проекта:

```bash
 git init -b main
 git add .
 git commit -m "Initial PlanCheck project"
 git remote add origin https://github.com/ВАШ_ЛОГИН/plancheck.git
 git push -u origin main
```

Замените ВАШ_ЛОГИН на своё имя пользователя. Авторизуйтесь через Git Credential Manager, GitHub CLI или другой поддерживаемый способ. Не отправляйте пароль, токен или ключ в чат/репозиторий. Если Git сообщает об отсутствии имени или email, задайте их локально как выше.

## Совместная работа

Реальные участники клонируют репозиторий, создают свои ветки (`git switch -c backend`, `git switch -c frontend`, `git switch -c qa`), выполняют содержательные изменения и тесты, делают коммиты и отправляют ветки (`git push -u origin ИМЯ_ВЕТКИ`). Открывают Pull Request в main, коллеги проверяют и объединяют изменения. Не создавайте фиктивные коммиты от чужих имён: историю авторства формирует фактическая работа команды. Автоматический workflow запускает тесты на GitHub при push/PR.

Загружайте исходники, README, тестовые чертежи, документацию и `.github/workflows/`. Не загружайте `.venv`, `__pycache__`, `.idea`, секреты, приватные чертежи или сторонние бинарники. `.gitignore` уже настроен. Если генератор создал проверенные DWG-примеры, их можно добавить в Git как часть учебного проекта.

Официальная справка: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
