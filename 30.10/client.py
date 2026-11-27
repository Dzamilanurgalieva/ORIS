import requests

url = "http://127.0.0.1:5000/notes"

res = requests.post(url, json={"author": "Иван", "text": "Текст 1"})
print(res.status_code, res.json())

res = requests.post(url, json={"text": "Текст 2"})
print(res.status_code, res.json())

res = requests.post(url, json={"author": "Петр", "text": "Текст 3"})
print(res.status_code, res.json())

res = requests.put(f"{url}/1", json={"author": "Иван", "text": "Полностью новый текст"})
print(res.status_code, res.json())

res = requests.put(f"{url}/1", json={"author": "Иван"})
print(res.status_code, res.json())

res = requests.put(f"{url}/99", json={"author": "Иван", "text": "Текст"})
print(res.status_code, res.json())

res = requests.get(url)
print(res.status_code, res.json())

res = requests.get(f"{url}?author=Петр")
print(res.status_code, res.json())

res = requests.get(f"{url}?limit=1&offset=1")
print(res.status_code, res.json())

res = requests.get(f"{url}?limit=101")
print(res.status_code, res.json())

res = requests.get(f"{url}?limit=abc")
print(res.status_code, res.json())

res = requests.get(f"{url}?offset=-5")
print(res.status_code, res.json())

res = requests.patch(f"{url}/1", json={"text": "Обновили только текст"})
print(res.status_code, res.json())

res = requests.patch(f"{url}/1", json={"author": "Новый Иван"})
print(res.status_code, res.json())

res = requests.patch(f"{url}/1", json={})
print(res.status_code, res.json())

res = requests.patch(f"{url}/99", json={"text": "Текст"})
print(res.status_code, res.json())

res = requests.get(f"{url}/1")
print(res.status_code, res.json())

res = requests.delete(f"{url}/1")
print(res.status_code)

res = requests.get(f"{url}/1")
print(res.status_code, res.json())