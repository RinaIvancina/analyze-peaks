#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import glob
import tkinter as tk
from tkinter import filedialog
from scipy.signal import find_peaks
import re
import sys

print("="*60)
print("🔬 АНАЛИЗ ПИКОВ РЕФЛЕКТОГРАММ")
print("   Диапазон: 2.0 - 5.0 м")
print("="*60)

# ============================================
# 📂 ВЫБОР ФАЙЛА
# ============================================
try:
    print("\n📁 СЕЙЧАС ОТКРОЕТСЯ ОКНО ВЫБОРА ФАЙЛА")
    print()
    print("💡 Выберите файл all_distances_summary.csv")
    print()

    input("▶️  Нажмите ENTER, когда будете готовы...")

    print("\n⏳ Открываю окно выбора файла...")
    print()

    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)

    file_path = filedialog.askopenfilename(
        title="Выберите all_distances_summary.csv",
        initialdir="/Users/a007/Desktop",
        filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")]
    )

    root.destroy()

    if not file_path:
        print("\n❌ Файл не выбран. Программа завершена.")
        sys.exit(0)

    print(f"\n✅ Выбран файл: {file_path}")

except KeyboardInterrupt:
    print("\n\n⚠️  Программа прервана пользователем.")
    sys.exit(0)

# ============================================
# 📥 ЗАГРУЗКА ДАННЫХ
# ============================================
print("\n📥 Загрузка данных...")

df = pd.read_csv(file_path, sep=';')
print(f"✅ Загружено: {df.shape[0]} строк × {df.shape[1]} колонок")

x_col = df.columns[0]
x = df[x_col].values

curve_cols = df.columns[1:]
print(f" Кривых для анализа: {len(curve_cols)}")

print()

# ============================================
# 🔬 ДИАПАЗОН 2-5 М
# ============================================
X_MIN = 2.0
X_MAX = 5.0

PEAK_HEIGHT_THRESHOLD = -80
PEAK_DISTANCE = 5
PEAK_PROMINENCE = 1

print(f"📍 Диапазон поиска и отображения: {X_MIN} - {X_MAX} м")
print(f"⚙️  Порог высоты: {PEAK_HEIGHT_THRESHOLD} дБ")
print()

# ============================================
#  ПОИСК ПИКОВ В ДИАПАЗОНЕ 2-5 М
# ============================================
all_peaks_data = []

for col in curve_cols:
    y = df[col].values
    
    match = re.search(r'(\d+(?:[,.]\d+)?)', col)
    if match:
        dist_cm = match.group(1).replace(',', '.')
        dist_label = f"{dist_cm} см"
    elif 'infinity' in col.lower():
        dist_label = "неопределено"
    else:
        dist_label = col
    
    print(f"📏 [{dist_label}]...", end=' ')
    
    # Ограничиваем диапазон 2-5 м
    mask = (x >= X_MIN) & (x <= X_MAX)
    x_subset = x[mask]
    y_subset = y[mask]
    
    if len(x_subset) == 0:
        print(f"⚠️  нет данных в диапазоне")
        continue
    
    # Ищем максимум
    max_idx = np.argmax(y_subset)
    max_val = y_subset[max_idx]
    
    if max_val < PEAK_HEIGHT_THRESHOLD:
        print(f"⚠️  нет пиков")
        continue
    
    peak_x = x_subset[max_idx]
    peak_y = max_val
    
    # FWHM
    half_max = peak_y - (peak_y - np.min(y_subset)) * 0.5
    
    left_idx = max_idx
    while left_idx > 0 and y_subset[left_idx] > half_max:
        left_idx -= 1
    
    right_idx = max_idx
    while right_idx < len(y_subset) - 1 and y_subset[right_idx] > half_max:
        right_idx += 1
    
    fwhm = right_idx - left_idx
    left_width = max_idx - left_idx
    right_width = right_idx - max_idx
    
    # Симметричность
    if right_width > 0:
        symmetry_ratio = left_width / right_width
    else:
        symmetry_ratio = 1.0
    
    symmetry_percent = min(symmetry_ratio, 1/symmetry_ratio) * 100 if symmetry_ratio > 0 else 0
    
    all_peaks_data.append({
        'Расстояние_измерения': dist_label,
        'Номер_пика': 1,
        'Положение_X_м': f"{peak_x:.4f}",
        'Высота_Y_дБ': f"{peak_y:.2f}",
        'Ширина_FWHM_точек': f"{fwhm:.1f}",
        'Левый_склон_точек': left_width,
        'Правый_склон_точек': right_width,
        'Симметричность_%': f"{symmetry_percent:.1f}",
        'Склон_доминирует': 'левый' if symmetry_ratio < 0.9 else ('правый' if symmetry_ratio > 1.1 else 'симметричный')
    })
    
    print(f"✅ X={peak_x:.4f} м, Y={peak_y:.2f} дБ")

print()

# ============================================
# 💾 СОХРАНЕНИЕ
# ============================================
peaks_df = pd.DataFrame(all_peaks_data)

output_folder = os.path.dirname(file_path)

peaks_csv_path = os.path.join(output_folder, 'peaks_analysis_full.csv')
peaks_df.to_csv(peaks_csv_path, index=False, sep=';')
print(f"✅ Сохранено: {peaks_csv_path}")

print("\n📋 Сводка:")
print("-" * 70)
for row in all_peaks_data:
    print(f"   {row['Расстояние_измерения']:15s} | X={row['Положение_X_м']:>8s} м | "
          f"Y={row['Высота_Y_дБ']:>7s} дБ | симм: {row['Симметричность_%']:>5s}%")

summary_df = pd.DataFrame(all_peaks_data)
summary_csv_path = os.path.join(output_folder, 'peaks_summary.csv')
summary_df.to_csv(summary_csv_path, index=False, sep=';')
print(f"\n✅ Сохранено: {summary_csv_path}")

# ============================================
# 📈 ГРАФИК С ДИАПАЗОНОМ 2-5 М
# ============================================
print("\n Построение графика...")

fig, axes = plt.subplots(2, 1, figsize=(20, 14))

ax1 = axes[0]
colors_list = plt.cm.rainbow(np.linspace(0, 1, len(curve_cols)))

for j, col in enumerate(curve_cols):
    y = df[col].values
    color = colors_list[j]
    
    match = re.search(r'(\d+(?:[,.]\d+)?)', col)
    if match:
        label = f"{match.group(1).replace(',', '.')} см"
    elif 'infinity' in col.lower():
        label = "неопр."
    else:
        label = col
    
    ax1.plot(x, y, color=color, linewidth=1.5, alpha=0.7, label=label)

# Отмечаем пики
for peak_row in all_peaks_data:
    px = float(peak_row['Положение_X_м'])
    py = float(peak_row['Высота_Y_дБ'])
    ax1.plot(px, py, 'ro', markersize=12, markeredgecolor='black', 
             markeredgewidth=2, zorder=10)

# УСТАНАВЛИВАЕМ ДИАПАЗОН 2-5 М
ax1.set_xlim(X_MIN, X_MAX)
ax1.set_title(f'Все рефлектограммы с пиками ({len(all_peaks_data)}/{len(curve_cols)} найдено)\nДиапазон: {X_MIN}-{X_MAX} м', 
              fontsize=16, fontweight='bold')
ax1.set_xlabel('Расстояние, м', fontsize=12)
ax1.set_ylabel('Мощность, дБ', fontsize=12)
ax1.legend(loc='upper right', fontsize=9, ncol=3)
ax1.grid(True, alpha=0.3)

# Второй график — симметричность
ax2 = axes[1]
distances = [d['Расстояние_измерения'] for d in all_peaks_data]
symmetries = [float(d['Симметричность_%']) for d in all_peaks_data]

bars = ax2.bar(range(len(distances)), symmetries, color=colors_list[:len(distances)], 
               edgecolor='black', linewidth=0.5)

ax2.set_xticks(range(len(distances)))
ax2.set_xticklabels(distances, rotation=45, ha='right', fontsize=10)
ax2.set_xlabel('Расстояние измерения', fontsize=12)
ax2.set_ylabel('Симметричность пика, %', fontsize=12)
ax2.set_title('Симметричность пиков по расстояниям', 
              fontsize=16, fontweight='bold')
ax2.axhline(y=100, color='green', linestyle='--', alpha=0.5, label='100% (идеал)')
ax2.axhline(y=80, color='orange', linestyle='--', alpha=0.5, label='80% (хорошо)')
ax2.set_ylim(0, 110)
ax2.legend()
ax2.grid(True, alpha=0.3, axis='y')

for bar, sym in zip(bars, symmetries):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
             f'{sym:.0f}%', ha='center', va='bottom', fontsize=8, fontweight='bold')

plt.tight_layout()

viz_path = os.path.join(output_folder, 'peaks_visualization.png')
plt.savefig(viz_path, dpi=150, bbox_inches='tight')
print(f"✅ График: {viz_path}")

plt.show()

print("\n" + "="*60)
print("🎉 ГОТОВО!")
print("="*60)