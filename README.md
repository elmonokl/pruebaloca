# Pipeline ETL (Pandas + NumPy)

Este proyecto contiene un script de ejemplo que carga un CSV con datos sucios, realiza limpieza, calcula medias móviles con NumPy y exporta datos limpios y métricas agrupadas.

Uso:

```bash
python etl_pipeline.py --input sample_data.csv --output cleaned_data.csv --agg aggregated_metrics.csv --window 3
```

Dependencias:

```bash
pip install -r requirements.txt
```

Archivos generados:

- `cleaned_data.csv`: dataset procesado listo para producción.
- `aggregated_metrics.csv`: métricas por categoría (count, mean, median, std).

Subir a GitHub:

```bash
git init
git add .
git commit -m "Add ETL pipeline example with sample data"
git branch -M main
git remote add origin <YOUR_GIT_URL>
git push -u origin main
```

Reemplaza `<YOUR_GIT_URL>` con la URL de tu repositorio.
