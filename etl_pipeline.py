#!/usr/bin/env python3
"""ETL pipeline de ejemplo usando Pandas y NumPy.

Este script muestra un pipeline ETL simplificado que:
- Carga un CSV con datos 'sucios' (duplicados, formatos de fecha inconsistentes, NA)
- Normaliza fechas y elimina duplicados
- Rellena valores numéricos faltantes por interpolación y por medias de grupo
- Calcula medias móviles usando NumPy
- Calcula métricas agregadas por categoría y exporta resultados a CSV

Los comentarios y docstrings están en español para facilitar su comprensión.
"""
import argparse
import logging
from pathlib import Path
import numpy as np
import pandas as pd


logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def load_data(path: Path) -> pd.DataFrame:
    # Lee el CSV desde la ruta indicada y devuelve un DataFrame
    logging.info(f"Cargando datos desde {path}")
    df = pd.read_csv(path)
    return df


def normalize_dates(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    # Convierte la columna de fecha a tipo datetime; valores inválidos serán NaT
    logging.info("Normalizando columna de fechas")
    df[date_col] = pd.to_datetime(
        df[date_col], dayfirst=False, errors="coerce", infer_datetime_format=True
    )
    return df


def fill_missing_numeric(df: pd.DataFrame, numeric_cols: list) -> pd.DataFrame:
    logging.info("Rellenando valores numéricos faltantes")
    # Ordenar por fecha ayuda a que la interpolación temporal sea coherente
    try:
        df = df.sort_values(by="date")
    except Exception:
        # Si no existe la columna 'date' o falla el orden, continuamos sin ordenar
        pass

    for col in numeric_cols:
        # Si la columna contiene NA, intentamos interpolar linealmente
        if df[col].isna().any():
            df[col] = df[col].interpolate(method="linear")

            # Si todavía quedan NA y existe columna 'category', rellenar por media de grupo
            if df[col].isna().any() and "category" in df.columns:
                grp_mean = df.groupby("category")[col].transform("mean")
                df[col] = df[col].fillna(grp_mean)

            # Finalmente, rellenar con la media global si persisten NA
            if df[col].isna().any():
                df[col] = df[col].fillna(df[col].mean())

    return df


def drop_duplicates(df: pd.DataFrame, subset=None) -> pd.DataFrame:
    # Elimina filas duplicadas opcionalmente por un subconjunto de columnas
    logging.info("Eliminando duplicados")
    return df.drop_duplicates(subset=subset)


def rolling_mean_numpy(series: pd.Series, window: int = 3) -> pd.Series:
    # Calcula una media móvil simple usando convolución de NumPy.
    # Usamos 'same' para mantener la misma longitud que la serie original.
    arr = series.to_numpy(dtype=float)
    if len(arr) < window:
        # Si la serie es más corta que la ventana, devolver NaNs
        return pd.Series(np.full_like(arr, np.nan), index=series.index)
    kernel = np.ones(window) / window
    conv = np.convolve(arr, kernel, mode="same")
    return pd.Series(conv, index=series.index)


def compute_group_stats(df: pd.DataFrame, group_col: str = "category", numeric_cols: list = None) -> pd.DataFrame:
    # Calcula conteo, media, mediana y desviación estándar por grupo
    logging.info("Calculando métricas agrupadas")
    if numeric_cols is None:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    agg = (
        df.groupby(group_col)[numeric_cols]
        .agg(["count", "mean", "median", "std"])
        .reset_index()
    )

    # Aplanar MultiIndex en columnas resultantes para facilitar la lectura
    agg.columns = ["_".join(filter(None, col)).strip("_") if isinstance(col, tuple) else col for col in agg.columns]
    return agg


def etl(path_in: Path, path_out: Path, agg_out: Path, rolling_window: int = 3):
    df = load_data(path_in)

    # Normalizar datos básicos
    df = normalize_dates(df, date_col="date")
    df = drop_duplicates(df)

    # Identificar columnas numéricas
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    df = fill_missing_numeric(df, numeric_cols=numeric_cols)

    # Añadir columnas de medias móviles calculadas con NumPy
    for col in numeric_cols:
        mm_col = f"{col}_rolling_{rolling_window}"
        # Para cada columna numérica añadimos una columna con la media móvil
        logging.info(f"Calculando media móvil para {col} -> {mm_col}")
        df[mm_col] = rolling_mean_numpy(df[col], window=rolling_window)

    # Calcular métricas agrupadas por categoría
    if "category" in df.columns:
        agg = compute_group_stats(df, group_col="category", numeric_cols=numeric_cols)
        agg.to_csv(agg_out, index=False)
        logging.info(f"Métricas agrupadas exportadas a {agg_out}")
    else:
        agg = pd.DataFrame()

    # Exportar dataset limpio
    df.to_csv(path_out, index=False)
    logging.info(f"Dataset limpio exportado a {path_out}")
    return df, agg


def parse_args():
    p = argparse.ArgumentParser(description="ETL pipeline de ejemplo: limpieza y análisis con Pandas y NumPy")
    p.add_argument("--input", "-i", required=False, default="sample_data.csv", help="CSV de entrada")
    p.add_argument("--output", "-o", required=False, default="cleaned_data.csv", help="CSV de salida limpio")
    p.add_argument("--agg", "-a", required=False, default="aggregated_metrics.csv", help="CSV con métricas agregadas por categoría")
    p.add_argument("--window", "-w", type=int, default=3, help="Window para medias móviles (entero)")
    return p.parse_args()


def main():
    args = parse_args()
    in_path = Path(args.input)
    out_path = Path(args.output)
    agg_path = Path(args.agg)
    etl(in_path, out_path, agg_path, rolling_window=args.window)


if __name__ == "__main__":
    main()
