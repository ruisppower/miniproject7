import pandas as pd
import matplotlib.pyplot as plt
import gspread
import vk_api
import random
import requests
import seaborn as sns
from gspread_dataframe import set_with_dataframe
from oauth2client.service_account import ServiceAccountCredentials
from io import BytesIO
from tqdm import tqdm  # чтобы видеть прогресс



df = pd.read_csv(r'C:\Users\Пользователь\Desktop\7_step_1_lesson.csv')
df1 = pd.read_csv(r'C:\Users\Пользователь\Desktop\7_2.csv')
df2 = pd.read_csv(r'C:\Users\Пользователь\Desktop\7_3.csv')

# График распределения посещений сайта по дням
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

# Определяем долю посещений с браузера Google Chrome
total_visits = df1['visits'].sum()
chrome_visits = df1.loc[df1['browser'] == 'Google Chrome', 'visits'].sum()
chrome_share = chrome_visits / total_visits * 100

# Суммарные посещения по каждому браузеру
total_visits_browser = df2.groupby('browser', as_index=False)['visits'].sum()
total_visits_browser = total_visits_browser.rename(columns={'visits': 'visits_total'})

# Суммарные посещения ботами по каждому браузеру
bot_visits = df2[df2['user_type'] == 'Robots'].groupby('browser', as_index=False)['visits'].sum()
bot_visits = bot_visits.rename(columns={'visits': 'visits_bot'})

# Объединяем таблицы
merged = pd.merge(total_visits_browser, bot_visits, on='browser', how='left')
merged['visits_bot'] = merged['visits_bot'].fillna(0)
merged['bot_share'] = merged['visits_bot'] / merged['visits_total']

# Загружаем результаты в Google Sheets
gc = gspread.service_account(filename=r'C:\Users\Пользователь\Desktop\rapid-math-474812-f4-7c03289878ca.json')
spreadsheet = gc.open_by_url("https://docs.google.com/spreadsheets/d/179puOnqxVLfWA9cdzoeGFt1RMRx7TASu7mC85fg_9Eo/edit")
worksheet = spreadsheet.sheet1
set_with_dataframe(worksheet, merged)
spreadsheet_link = spreadsheet.url

# Отправляем ссылку в VK
vk_session = vk_api.VkApi(token='здесь должен быть токен')
vk = vk_session.get_api()
vk.messages.send(chat_id=1, random_id=random.randint(1, 1000000),
                 message=f"Ссылка на Google Spreadsheet с результатами анализа: {spreadsheet_link}")

# Данные другого аналитика
r = requests.get('ссылка на данные')
data = r.content
df = pd.read_csv(BytesIO(data))

df_other = df
df_my = df2
merged_full = pd.merge(df_my, df_other, on=['browser', 'user_type'], how='inner')
merged_full['visits_per_user'] = merged_full['visits'] / merged_full['users']

chrome_bots = merged_full[
    (merged_full['browser'] == 'Google Chrome') &
    (merged_full['user_type'] == 'Robots')
]

result = round(chrome_bots['visits_per_user'].values[0])
print(f"Боты с браузера Google Chrome совершают в среднем {result} визитов на пользователя.")


# Работа с API Метрополитен-музея
q = "sunflowers"
r = requests.get(f"https://collectionapi.metmuseum.org/public/collection/v1/search?q={q}")
r.raise_for_status()
res = r.json()

sunflower_ids = res.get("objectIDs") or []
print(f"Найдено объектов: {len(sunflower_ids)}")

# Проверим объект с id 437980
object_id = 437980
r_test = requests.get(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{object_id}')
r_test.raise_for_status()
obj_test = r_test.json()
print(f"Название: {obj_test['title']}")
print(f"Художник: {obj_test['artistDisplayName']}")
print(f"Культура: {obj_test['culture']}")


# === Новый блок: собираем данные по всем найденным объектам ===
objects_data = []
for obj_id in tqdm(sunflower_ids[:100]):  # ограничим 100 запросов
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
print("\nПример собранных данных:")
print(df_sunflowers.head())

# Считаем, сколько объектов относятся к японской культуре
japan_count = df_sunflowers[df_sunflowers["culture"] == "Japan"].shape[0]
print(f"\nКоличество объектов, относящихся к японской культуре: {japan_count}")



# Поиск объектов в департаменте Asian Art по тегу "cat"
r = requests.get("https://collectionapi.metmuseum.org/public/collection/v1/search?departmentId=6&q=cat")
r.raise_for_status()
cats = r.json()

# Список ID найденных объектов
cat_ids = cats.get("objectIDs") or []
print(f"Найдено объектов: {len(cat_ids)}")

# Проверим первые несколько ID
print("Первые 10 ID:", cat_ids[:10])

# Сбор информации об объектах (до 1000, чтобы не перегружать API)
objects_info = []

for oid in tqdm(cat_ids[:1000], desc="Сбор данных об объектах"):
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
    except Exception as e:
        # если API вернул ошибку — просто пропускаем объект
        print(f"Ошибка для ID {oid}: {e}")
        continue

# Создаём DataFrame
df_cats = pd.DataFrame(objects_info)
print("\nПервые 5 записей:")
print(df_cats.head())


# Считаем, сколько работ приходится на каждый период
period_counts = df_cats['period'].value_counts(dropna=False)

print("\nКоличество работ по периодам:")
print(period_counts)

# Находим период, в котором было выполнено наибольшее количество работ
top_period = period_counts.idxmax()
print(f"\nПериод, в котором выполнено наибольшее количество работ: {top_period}")
