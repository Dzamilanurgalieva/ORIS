import matplotlib.pyplot as plt

# Данные
months = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь']
price_index = [1.0, 2.1, 4.4, 7.9, 10.9, 12.6, 12.9, 14.3, 15.5]
money_supply = [17, 29, 47, 79, 125, 210, 316, 270, 691]

fig, ax1 = plt.subplots(figsize=(10, 6))

# Первая ось (Индекс цен)
color1 = 'tab:red'
ax1.set_xlabel('Месяц 1922 года')
ax1.set_ylabel('Индекс розничных цен (январь=1)', color=color1)
ax1.plot(months, price_index, color=color1, marker='o', label='Индекс цен')
ax1.tick_params(axis='y', labelcolor=color1)

# Вторая ось (Денежная масса)
ax2 = ax1.twinx()  
color2 = 'tab:blue'
ax2.set_ylabel('Бумажные деньги (трлн руб.)', color=color2)
ax2.plot(months, money_supply, color=color2, marker='s', linestyle='--', label='Денежная масса')
ax2.tick_params(axis='y', labelcolor=color2)

plt.title('Динамика цен и денежной массы в 1922 г. (Москва)')
fig.tight_layout()  
plt.grid(True, linestyle='--', alpha=0.6)
plt.show()