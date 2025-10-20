📊 Анализ данных Яндекс.Метрики и работа с API Метрополитен-музея
🧩 Описание проекта

Этот мини-проект объединяет несколько аналитических задач:

Анализ поведения пользователей на сайте Яндекс.Метрики по выгруженным датасетам.

Автоматизация выгрузки и отправки результатов в Google Sheets и ВКонтакте.

Работа с публичным API Метрополитен-музея (The Met Museum API): поиск, сбор и анализ данных об экспонатах.

⚙️ Используемые библиотеки
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import gspread
import vk_api
import random
import requests
from io import BytesIO
from tqdm import tqdm
from gspread_dataframe import set_with_dataframe
from oauth2client.service_account import ServiceAccountCredentials

📈 1. Анализ данных Яндекс.Метрики
🔹 График распределения посещений по дням

Загружаем данные, группируем по дате и типу пользователя (боты / люди) и строим график:

df = pd.read_csv('7_step_1_lesson.csv')
df['date'] = pd.to_datetime(df['date'])
grouped = df.groupby(['date', 'user_type'], as_index=False)['visits'].sum()

plt.figure(figsize=(10, 5))
for user_type in grouped['user_type'].unique():
    subset = grouped[grouped['user_type'] == user_type]
    plt.plot(subset['date'], subset['visits'], marker='o', label=user_type)

plt.title('Распределение посещений сайта по дням')
plt.xlabel('Дата')
plt.ylabel('Количество посещений')
plt.legend(title='Тип пользователя')
plt.grid(True)
plt.tight_layout()


📊 Результат: видно, как по дням меняется активность пользователей и ботов.

🔹 Доля посещений с браузера Google Chrome
df1 = pd.read_csv('7_2.csv')
total_visits = df1['visits'].sum()
chrome_visits = df1.loc[df1['browser'] == 'Google Chrome', 'visits'].sum()
chrome_share = chrome_visits / total_visits * 100


✅ Результат: доля посещений с Google Chrome в процентах.

🔹 Определение доли ботов по браузерам
df2 = pd.read_csv('7_3.csv')

# Общее количество посещений по браузерам
total_visits_browser = df2.groupby('browser', as_index=False)['visits'].sum()
total_visits_browser = total_visits_browser.rename(columns={'visits': 'visits_total'})

# Посещения ботами
bot_visits = df2[df2['user_type'] == 'Robots'].groupby('browser', as_index=False)['visits'].sum()
bot_visits = bot_visits.rename(columns={'visits': 'visits_bot'})

# Объединяем и вычисляем долю ботов
merged = pd.merge(total_visits_browser, bot_visits, on='browser', how='left')
merged['visits_bot'] = merged['visits_bot'].fillna(0)
merged['bot_share'] = merged['visits_bot'] / merged['visits_total']


📈 Результат: браузер с наибольшей долей ботов от общего числа посещений.

🔹 Отправка отчета в Google Sheets и VK
gc = gspread.service_account(filename='service_account.json')
spreadsheet = gc.open_by_url("https://docs.google.com/spreadsheets/d/179puOnqxVLfWA9cdzoeGFt1RMRx7TASu7mC85fg_9Eo/edit")
worksheet = spreadsheet.sheet1
set_with_dataframe(worksheet, merged)
spreadsheet_link = spreadsheet.url

# Отправка ссылки через VK API
vk_session = vk_api.VkApi(token='ВАШ_VK_TOKEN')
vk = vk_session.get_api()
vk.messages.send(chat_id=1, random_id=random.randint(1, 1000000),
                 message=f"Ссылка на Google Spreadsheet с результатами анализа: {spreadsheet_link}")


📬 Результат: отчет автоматически отправляется в таблицу Google и в сообщение VK.

🔹 Совместный отчет с другим аналитиком
r = requests.get('https://docs.google.com/spreadsheets/d/e/2PACX-1vQWMsvBTVio9C7IOOxfFO9C15BRHyME-_ENHqBodDOjuiHwk9fCuF5hUVmDs497PZOqPYK3exdSikOK/pub?gid=1006633900&single=true&output=csv')
df_other = pd.read_csv(BytesIO(r.content))

merged_full = pd.merge(df2, df_other, on=['browser', 'user_type'], how='inner')
merged_full['visits_per_user'] = merged_full['visits'] / merged_full['users']

chrome_bots = merged_full[
    (merged_full['browser'] == 'Google Chrome') &
    (merged_full['user_type'] == 'Robots')
]
result = round(chrome_bots['visits_per_user'].values[0])


📌 Результат: боты с Chrome совершают в среднем result визитов на пользователя.

🏛️ 2. Работа с API Метрополитен-музея
🔹 Поиск объектов по слову sunflowers
q = "sunflowers"
r = requests.get(f"https://collectionapi.metmuseum.org/public/collection/v1/search?q={q}")
res = r.json()
sunflower_ids = res.get("objectIDs") or []

🔹 Получение информации об объектах
objects_data = []
for obj_id in tqdm(sunflower_ids[:100]):
    r_obj = requests.get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{obj_id}")
    if r_obj.status_code != 200:
        continue
    data = r_obj.json()
    objects_data.append({
        "objectID": data.get("objectID"),
        "title": data.get("title"),
        "artistDisplayName": data.get("artistDisplayName"),
        "department": data.get("department"),
        "objectBeginDate": data.get("objectBeginDate"),
        "objectEndDate": data.get("objectEndDate"),
        "period": data.get("period"),
        "objectName": data.get("objectName"),
        "culture": data.get("culture")
    })

df_sunflowers = pd.DataFrame(objects_data)


🖼️ Результат: таблица с данными об экспонатах, включая название, автора, культуру и период.

🔹 Анализ культуры
japan_count = df_sunflowers[df_sunflowers["culture"] == "Japan"].shape[0]


🈶 Результат: количество объектов, относящихся к японской культуре — japan_count.

🔹 Поиск по тегу cat в департаменте «Asian Art»
r = requests.get("https://collectionapi.metmuseum.org/public/collection/v1/search?departmentId=6&q=cat")
cats = r.json()
cat_ids = cats.get("objectIDs") or []

objects_info = []
for oid in tqdm(cat_ids[:1000]):
    try:
        r_obj = requests.get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        r_obj.raise_for_status()
        obj = r_obj.json()
        objects_info.append({
            "objectID": obj.get("objectID"),
            "title": obj.get("title"),
            "artistDisplayName": obj.get("artistDisplayName"),
            "department": obj.get("department"),
            "objectBeginDate": obj.get("objectBeginDate"),
            "objectEndDate": obj.get("objectEndDate"),
            "period": obj.get("period"),
            "objectName": obj.get("objectName"),
            "culture": obj.get("culture")
        })
    except:
        continue

df_cats = pd.DataFrame(objects_info)
top_period = df_cats['period'].value_counts().idxmax()


📅 Результат: период с наибольшим количеством работ — top_period.

✅ Выводы

Построен анализ поведения пользователей и ботов на сайте Яндекс.Метрики.

Определена доля посещений с различных браузеров и активность ботов.

Данные автоматически выгружены и отправлены в Google Sheets и VK.

Освоены принципы работы с API Метрополитен-музея: поиск, сбор, агрегация и анализ культурных данных.
