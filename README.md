# Каталог оренди житла та гуртожитків (NoSQL · MongoDB)

Вебзастосунок для пошуку, публікації та адміністрування оголошень про оренду житла (квартир, студій, кімнат у гуртожитках і колівінгах) з використанням документоорієнтованої бази даних **MongoDB**, бекенду на **FastAPI** та інтерфейсу на **HTML + Tailwind CSS**.

## Технологічний стек

* **База даних:** MongoDB (локальний сервер або MongoDB Atlas)
* **Backend:** Python 3, FastAPI, PyMongo, Pydantic, python-dotenv, Uvicorn
* **Frontend:** HTML5, Vanilla JavaScript (Fetch API), Tailwind CSS

## Структура проєкту

```text
rental-catalog-nosql/
├── main.py              # REST API та маршрути HTML-сторінок (FastAPI)
├── seed.py              # Генерація 50 тестових оголошень та створення індексів
├── requirements.txt     # Залежності Python
├── .gitignore           # Виключення секретів та службових директорій
├── README.md            # Документація проєкту
└── static/
    ├── index.html       # Головна сторінка каталогу з фільтрацією та картками
    ├── create.html      # Форма створення нового оголошення
    └── listing.html     # Сторінка деталей оголошення та додавання відгуків

Особливості реалізації MongoDB
Гнучка схема документів: колекція listings містить вкладені об'єкти (address, extra_specs) та масиви (amenities, reviews).

Фільтрація на рівні БД:

$regex (з опцією "i") — регістронезалежний пошук за містом і районом;

$gte та $lte — діапазон цін;

$all — пошук об'єктів, що мають усі вибрані зручності одночасно.

Модифікація та видалення: оновлення ціни й статусу доступності через $set, додавання нових відгуків у вкладений масив через $push, видалення документів за ObjectId.

Індексація: у скрипті seed.py створюються індекси для полів address.city, address.district, price, rooms та amenities.

Локальний запуск
Клонуйте репозиторій та створіть віртуальне середовище:

Bash
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate # Linux / macOS
Встановіть залежності:

Bash
pip install -r requirements.txt
Створіть файл .env у корені проєкту:

Фрагмент коду
MONGO_URI=mongodb://localhost:27017
DB_NAME=rental_catalog_db
COLLECTION_NAME=listings
Заповніть базу тестовими даними (50 оголошень) та створіть індекси:

Bash
python seed.py
Запустіть сервер:

Bash
uvicorn main:app --reload
Застосунок буде доступний за адресою http://127.0.0.1:8000 (документація Swagger UI — http://127.0.0.1:8000/docs).