"""Выполнение 7 обязательных упражнений (Раздел 8 ЛР №5, Вариант Б, N = 19)."""

from __future__ import annotations

from telemetry_cleaner import config, detectors


def run_all_exercises(student_n: int = 19) -> None:
    base_series = detectors.build_series_16h(student_n)

    # ------------------------------------------------------------------
    # Упражнение 1. Чувствительность порога Z-оценки (k = 1.5, 2.0, 3.0)
    # ------------------------------------------------------------------
    print("=" * 76)
    print("УПРАЖНЕНИЕ 1. Чувствительность порога Z-оценки (k = 1.5, 2.0, 3.0)")
    print("=" * 76)
    for k in (1.5, 2.0, 3.0):
        low, high = detectors.get_zscore_bounds(base_series, k)
        hours = [h for h, v in enumerate(base_series, start=1) if v < low or v > high]
        print(f"k = {k:.1f} | Границы: [{low:.2f}; {high:.2f}] атм | Найденные часы: {hours}")

    # ------------------------------------------------------------------
    # Упражнение 2. Эффект маскирования выбросов (час 10 -> 1000.0 атм)
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 2. Эффект маскирования выбросов (10-й час = 1000.0 атм)")
    print("=" * 76)
    masked_series = list(base_series)
    masked_series[9] = 1000.0
    m_mean = detectors.calc_mean(masked_series)
    m_std = detectors.calc_std(masked_series, m_mean)
    m_z_low, m_z_high = detectors.get_zscore_bounds(masked_series, config.Z_K)
    m_iqr_low, m_iqr_high = detectors.get_iqr_bounds(masked_series, config.IQR_FACTOR)
    m_z_hours = [h for h, v in enumerate(masked_series, start=1) if v < m_z_low or v > m_z_high]
    m_iqr_hours = [h for h, v in enumerate(masked_series, start=1) if v < m_iqr_low or v > m_iqr_high]
    z_h5 = abs(masked_series[4] - m_mean) / m_std
    z_h14 = abs(masked_series[13] - m_mean) / m_std
    z_h10 = abs(masked_series[9] - m_mean) / m_std
    print(f"Ряд со шпилькой 1000.0: {masked_series}")
    print(f"Среднее: {m_mean:.2f} атм | СКО: {m_std:.2f} атм")
    print(f"Коридор 2*sigma: [{m_z_low:.2f}; {m_z_high:.2f}] атм -> найдены часы: {m_z_hours}")
    print(f"Z-оценки: час 5 = {z_h5:.2f}, час 10 = {z_h10:.2f}, час 14 = {z_h14:.2f}")
    print(f"Коридор 1.5*IQR: [{m_iqr_low:.2f}; {m_iqr_high:.2f}] атм -> найдены часы: {m_iqr_hours}")

    # ------------------------------------------------------------------
    # Упражнение 3. Двухпроходная (итеративная) очистка ряда (на ряде с 1000.0)
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 3. Двухпроходная (итеративная) очистка ряда (Z-score 2*sigma)")
    print("=" * 76)
    # Проход 1
    p1_low, p1_high = detectors.get_zscore_bounds(masked_series, config.Z_K)
    pass1_outliers = [(h, v) for h, v in enumerate(masked_series, start=1) if v < p1_low or v > p1_high]
    pass1_cleaned = detectors.filter_by_bounds(masked_series, p1_low, p1_high)
    # Проход 2
    p2_mean = detectors.calc_mean(pass1_cleaned)
    p2_std = detectors.calc_std(pass1_cleaned, p2_mean)
    p2_low, p2_high = detectors.get_zscore_bounds(pass1_cleaned, config.Z_K)
    pass2_outliers = [
        (h, v) for h, v in enumerate(masked_series, start=1)
        if (p1_low <= v <= p1_high) and (v < p2_low or v > p2_high)
    ]
    pass2_cleaned = detectors.filter_by_bounds(pass1_cleaned, p2_low, p2_high)
    print(f"Проход 1: границы [{p1_low:.2f}; {p1_high:.2f}], найдено: {pass1_outliers}, осталось {len(pass1_cleaned)} точек")
    print(f"Проход 2: ср. = {p2_mean:.2f}, СКО = {p2_std:.2f}, границы [{p2_low:.2f}; {p2_high:.2f}]")
    print(f"Проход 2: дополнительно найдены выбросы: {pass2_outliers}")
    print(f"Итоговый очищенный ряд ({len(pass2_cleaned)} точек): {pass2_cleaned}")

    # ------------------------------------------------------------------
    # Упражнение 4. Опасность удаления элементов во время цикла (.remove)
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 4. Опасность удаления элементов во время цикла (.remove)")
    print("=" * 76)
    iqr_low, iqr_high = detectors.get_iqr_bounds(base_series, config.IQR_FACTOR)
    buggy = list(base_series)
    buggy[3] = 110.0  # 4-й час — выброс
    buggy[4] = 110.0  # 5-й час — второй выброс подряд!
    print(f"Исходный ряд с двумя выбросами подряд (часы 4 и 5 = 110.0): {buggy}")
    for val in buggy:
        if val < iqr_low or val > iqr_high:
            buggy.remove(val)
    print(f"После ОШИБОЧНОГО цикла с .remove() (осталось {len(buggy)} эл., 110.0 пропущен!): {buggy}")
    safe_cleaned = detectors.filter_by_bounds(
        [110.0 if i in (3, 4) else v for i, v in enumerate(base_series)],
        iqr_low,
        iqr_high,
    )
    print(f"После ПРАВИЛЬНОЙ фильтрации в новый список ({len(safe_cleaned)} эл.): {safe_cleaned}")

    # ------------------------------------------------------------------
    # Упражнение 5. Импутация полусуммой соседних часов
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 5. Импутация (замещение полусуммой двух соседних часов)")
    print("=" * 76)
    neighbor_imputed = detectors.replace_outliers_with_neighbor_avg(base_series, iqr_low, iqr_high)
    print(f"Исходный ряд (16 ч):       {base_series}")
    print(f"Замещение соседями (16 ч): {neighbor_imputed}")
    for h in (5, 10, 14):
        idx = h - 1
        print(
            f"  Час {h}: было {base_series[idx]:.2f} -> стало {neighbor_imputed[idx]:.2f} "
            f"(среднее часов {h-1} [{base_series[idx-1]:.2f}] и {h+1} [{base_series[idx+1]:.2f}])"
        )

    # ------------------------------------------------------------------
    # Упражнение 6. Доля бракованной телеметрии (Процент потерь данных)
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 6. Доля бракованной телеметрии (Качество канала связи)")
    print("=" * 76)
    iqr_anomalies = [(h, v) for h, v in enumerate(base_series, start=1) if v < iqr_low or v > iqr_high]
    rate, verdict = detectors.evaluate_channel_quality(len(base_series), len(iqr_anomalies))
    print(f"Всего замеров: {len(base_series)} | Выбросов (1.5*IQR): {len(iqr_anomalies)} -> {iqr_anomalies}")
    print(f"Доля брака: {len(iqr_anomalies)} / {len(base_series)} * 100% = {rate:.2f}% -> Вердикт: {verdict}")

    # ------------------------------------------------------------------
    # Упражнение 7. Защита от вырожденного (константного) ряда
    # ------------------------------------------------------------------
    print("\n" + "=" * 76)
    print("УПРАЖНЕНИЕ 7. Защита от вырожденного ряда (Залипание датчика)")
    print("=" * 76)
    const_series = [227.5] * 16
    c_mean = detectors.calc_mean(const_series)
    c_std = detectors.calc_std(const_series, c_mean)
    c_q1, c_q3, c_iqr = detectors.calc_quartiles_iqr(const_series)
    c_z_scores = [abs(x - c_mean) / c_std if c_std > 0 else 0.0 for x in const_series]
    c_z_low, c_z_high = detectors.get_zscore_bounds(const_series, config.Z_K)
    c_iqr_low, c_iqr_high = detectors.get_iqr_bounds(const_series, config.IQR_FACTOR)
    print(f"Константный ряд (16 ч): {const_series}")
    print(f"Среднее = {c_mean:.2f} | СКО (std) = {c_std:.2f} | Q1 = {c_q1:.2f}, Q3 = {c_q3:.2f}, IQR = {c_iqr:.2f}")
    print(f"Коридор Z-score: [{c_z_low:.2f}; {c_z_high:.2f}] | Коридор IQR: [{c_iqr_low:.2f}; {c_iqr_high:.2f}]")
    print(f"Z-оценки с защитой if std > 0 else 0.0: {c_z_scores[:4]} ... (все = 0.0, ZeroDivisionError предотвращён)")


if __name__ == "__main__":
    run_all_exercises(19)
