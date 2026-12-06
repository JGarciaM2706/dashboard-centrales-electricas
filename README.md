# ⚡ Centrales eléctricas del mundo: dashboard interactivo

Dashboard en **Streamlit** que comunica, para una audiencia no técnica, los resultados del análisis exploratorio de datos (EDA) de la **Global Power Plant Database** del World Resources Institute (WRI).

> 🔗 **Dashboard publicado:** https://dashboard-centrales-electricas-5dk9crzxl7n9hriksysfsw.streamlit.app/

![Captura del dashboard](capturas/dashboard.png)

## Descripción del proyecto

Este proyecto es la **Tarea 4** (comunicación de resultados mediante dashboard interactivo) del curso *Programación para el análisis de datos* (203008069) de la UNAD. Convierte el EDA de la Tarea 3 en un producto publicado en internet: los mismos datos, los mismos gráficos y las mismas conclusiones, pero presentados de forma interactiva para un directivo o profesional sin formación en estadística.

El análisis busca responder tres preguntas: **qué tipos de centrales eléctricas hay en el mundo, qué tan grandes son y cómo ha crecido la capacidad instalada con el tiempo**. El dashboard permite filtrar por combustible, país, capacidad y año de entrada en operación, y actualiza en tiempo real las métricas, la tabla y cinco gráficos (solo se calcula la sección que el usuario está viendo). Incluye además la validación estadística de la Tarea 3 (prueba t, Hidroeléctrica vs. Solar) explicada en lenguaje claro y una narrativa de hallazgos con recomendaciones.

### Dataset

**Global Power Plant Database v1.1.0 (2018)**, publicada por el WRI y distribuida en Kaggle: 28.664 centrales de 164 países y 22 columnas (capacidad en MW, combustible principal, año de puesta en servicio, ubicación, propietario, etc.). Se eligió por su relevancia para la planeación energética y porque su capacidad muy asimétrica (pocas plantas gigantes y muchas pequeñas) permite ilustrar la diferencia entre *cantidad* y *capacidad*. El archivo `global_power_plant_database.csv` está incluido en este repositorio (≈7,6 MB).

## Hallazgos principales del EDA

1. **Cantidad ≠ capacidad.** La hidroeléctrica es el tipo con más centrales (24,5 %), pero el carbón, con solo 7,6 % de las centrales, aporta 34,9 % de la capacidad total. Solar y eólica suman 36,7 % de las centrales y solo 5,4 % de la capacidad.
2. **Pocas centrales gigantes concentran la capacidad.** El 5,5 % de las centrales (≥ 1.000 MW) aporta el 55,3 % de la capacidad; el promedio (186,1 MW) es diez veces la mediana (18,6 MW).
3. **Hidroeléctricas vs. solares.** Las hidroeléctricas son en promedio mucho mayores (148,7 frente a 10,6 MW); la prueba t (t = 20,68; p = 2,89 × 10⁻⁹²) indica que la diferencia no parece obra del azar.
4. **La capacidad nueva por año creció:** de ~40 GW/año en los años 90 a ~112 GW/año entre 2005 y 2015 (máximo de 141,7 GW en 2015). La caída posterior es muy probablemente un efecto de los datos (base de 2018), no un freno real.
5. **Límites de los datos.** El 47,8 % de las centrales no tiene año de puesta en servicio y la generación real está casi vacía, por lo que se analizó la capacidad instalada.

## Estructura del repositorio

```
├── app.py                              # Código principal del dashboard
├── global_power_plant_database.csv     # Dataset (WRI)
├── requirements.txt                    # Dependencias
├── README.md                           # Este documento
└── capturas/
    └── dashboard.png                   # Captura del dashboard funcionando
```

## Instalación y ejecución local

1. **Clone el repositorio** (o descargue el ZIP y descomprímalo):
   ```bash
   git clone https://github.com/JGarciaM2706/dashboard-centrales-electricas.git
   cd dashboard-centrales-electricas
   ```
2. **(Recomendado) Cree un entorno virtual:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # En Windows: .venv\Scripts\activate
   ```
3. **Instale las dependencias:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Ejecute el dashboard:**
   ```bash
   streamlit run app.py
   ```
5. Abra **http://localhost:8501** en el navegador.

## Secciones del dashboard

| Sección | Contenido |
|---|---|
| **Sidebar** | Filtros: combustible (`multiselect`), país (`selectbox`), capacidad y año de entrada en operación (`slider` de rango) y un checkbox para incluir o no las centrales sin año |
| **Exploración de datos** | Métricas (`st.metric`): registros, media, desviación estándar, mediana y capacidad total; tabla `st.dataframe` filtrable |
| **Visualizaciones** | Barras, cajas, violín, tendencia temporal y mapa (Gráficos 1, 2, 5, 7 y 8 de la Tarea 3), todos conectados a los filtros |
| **Validación estadística** | Prueba t Hidroeléctrica vs. Solar (Tarea 3, Parte 1.5) con interpretación en lenguaje claro |
| **Hallazgos** | Narrativa en cuatro preguntas: ¿qué analicé?, ¿qué encontré?, ¿qué significa?, ¿qué se recomendaría? (incluye la relación capacidad–generación, r = 0,87) |

## Autor

- **Estudiante:** Jesus Alberto Garcia Martinez
- **Curso:** Programación para el análisis de datos (203008069), grupo 8
- **Universidad:** Universidad Nacional Abierta y a Distancia (UNAD)
- **Fecha:** 3 de diciembre de 2026

## Fuente de los datos

Global Energy Observatory, Google, KTH Royal Institute of Technology in Stockholm, Enipedia, & World Resources Institute. (2018). *Global Power Plant Database* [Conjunto de datos]. World Resources Institute. https://datasets.wri.org/dataset/globalpowerplantdatabase
