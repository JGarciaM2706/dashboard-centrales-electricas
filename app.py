"""
Dashboard interactivo: Centrales eléctricas del mundo
=====================================================
Tarea 4 · Comunicación de resultados mediante dashboard interactivo
Curso: Programación para el análisis de datos (203008069) · UNAD

Este dashboard es la extensión comunicativa del EDA de la Tarea 3
(Dataset B: Global Power Plant Database, WRI). Usa los mismos datos, los
mismos gráficos y las mismas conclusiones, presentados para una audiencia
no técnica.

Ejecución local:  streamlit run app.py

Versión revisada tras el Ejercicio IA T4-B (ver documento de experimentación con IA).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from matplotlib.lines import Line2D

st.set_page_config(
    page_title="Centrales eléctricas del mundo",
    layout="wide",
)
sns.set_theme(style="whitegrid", font_scale=0.95)

# ----------------------------------------------------------------------------
# CONSTANTES
# ----------------------------------------------------------------------------
# Ruta relativa al archivo: funciona igual en local y en Streamlit Cloud.
DATA_PATH = Path(__file__).parent / "global_power_plant_database.csv"

# Nombres en español de los combustibles (columna original: fuel1).
COMBUSTIBLES = {
    "Hydro": "Hidroeléctrica", "Solar": "Solar", "Wind": "Eólica",
    "Gas": "Gas", "Oil": "Petróleo", "Coal": "Carbón",
    "Biomass": "Biomasa", "Waste": "Residuos", "Nuclear": "Nuclear",
    "Geothermal": "Geotérmica", "Cogeneration": "Cogeneración",
    "Storage": "Almacenamiento", "Other": "Otro",
    "Petcoke": "Coque de petróleo", "Wave and Tidal": "Olas y mareas",
}

# Rangos de capacidad definidos en la Parte 2 de la Tarea 3.
BINS = [0, 10, 100, 1000, np.inf]
ETIQUETAS = ["Pequeña (<10 MW)", "Mediana (10–100 MW)",
             "Grande (100–1000 MW)", "Mega (≥1000 MW)"]

# Secciones del dashboard (navegación: solo se calcula la sección elegida).
SECCIONES = ["📊 Exploración de datos", "📈 Visualizaciones",
             "🧪 Validación estadística", "📝 Hallazgos"]

# Valores permitidos en el filtro de capacidad (escala aproximadamente logarítmica,
# porque la capacidad es muy asimétrica: mediana 18,6 MW, máximo 22.500 MW).
PASOS_CAPACIDAD = [1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000]

# Resultado de la prueba estadística de la Tarea 3 (Parte 1.5).
# Se reutilizan tal cual; no se recalculan en el dashboard.
T3 = {
    "n_hydro": 7034, "n_solar": 5424,
    "media_hydro": 148.69, "media_solar": 10.63,
    "mediana_hydro": 20.00, "mediana_solar": 4.77,
    "t": 20.6764, "p": "2,89 × 10⁻⁹²", "alpha": 0.05,
    "levene": 310.63, "levene_p": "1,08 × 10⁻⁶⁸",
    "t_log": 60.075, "u": 29_028_992,
}


# ----------------------------------------------------------------------------
# UTILIDADES
# ----------------------------------------------------------------------------
def fmt(x, dec=0):
    """Formato numérico en español (punto de miles, coma decimal)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data(show_spinner="Cargando datos…")
def cargar_datos():
    """Carga el CSV y aplica la misma limpieza de la Tarea 3."""
    df = pd.read_csv(DATA_PATH, low_memory=False)

    # Parte 0 (T3): coordenadas imposibles -> NaN (17 registros, todos de China).
    inval = (df["latitude"].notna() & ~df["latitude"].between(-90, 90)) | (
        df["longitude"].notna() & ~df["longitude"].between(-180, 180)
    )
    df.loc[inval, ["latitude", "longitude"]] = np.nan

    # Variables derivadas de la Tarea 3.
    df["anio_servicio"] = np.floor(df["commissioning_year"])
    df["rango_capacidad"] = pd.cut(
        df["capacity_mw"], bins=BINS, labels=ETIQUETAS,
        right=False, include_lowest=True,
    )
    df["combustible"] = (
        df["fuel1"].map(COMBUSTIBLES).fillna(df["fuel1"]).fillna("Sin dato")
    )
    return df


@st.cache_data(show_spinner=False)
def resumen_global(_df):
    """Cifras de la narrativa calculadas desde los datos (una sola fuente de verdad)."""
    d = _df[_df["fuel1"].notna()]
    n = d["combustible"].value_counts(normalize=True) * 100
    cap = d.groupby("combustible")["capacity_mw"].sum()
    cap = cap / cap.sum() * 100
    c = _df["capacity_mw"]
    mega = c >= 1000
    anual = _df.groupby("anio_servicio")["capacity_mw"].sum() / 1000
    par = _df[["capacity_mw", "generation_gwh_2016"]].dropna()
    return {
        "n_carbon": n["Carbón"], "cap_carbon": cap["Carbón"],
        "n_hidro": n["Hidroeléctrica"],
        "n_solar_eolica": n["Solar"] + n["Eólica"], "cap_solar_eolica": cap["Solar"] + cap["Eólica"],
        "cap_carbon_gas": cap["Carbón"] + cap["Gas"],
        "n_mega": mega.mean() * 100, "cap_mega": c[mega].sum() / c.sum() * 100,
        "media": c.mean(), "mediana": c.median(),
        "sin_anio": _df["commissioning_year"].isna().mean() * 100,
        "gw_90s": anual.loc[1990:1999].mean(), "gw_0515": anual.loc[2005:2015].mean(),
        "gw_max": anual.max(), "anio_max": int(anual.idxmax()),
        "r_cap_gen": par.corr().iloc[0, 1],
        "rho_cap_gen": par.corr(method="spearman").iloc[0, 1],
        "n_cap_gen": len(par), "pct_cap_gen": len(par) / len(_df) * 100,
    }


def filtrar(df, combustibles, pais, rango_cap, rango_anio, incluir_sin_anio):
    """Aplica los filtros del sidebar y devuelve el subconjunto."""
    m = df["combustible"].isin(combustibles)
    m &= df["capacity_mw"].between(rango_cap[0], rango_cap[1])
    if pais != "Todos los países":
        m &= df["country_long"] == pais
    en_rango = df["anio_servicio"].between(rango_anio[0], rango_anio[1])
    m &= en_rango | (df["anio_servicio"].isna() & incluir_sin_anio)
    return df[m]


# Colores intuitivos y fijos por combustible (no cambian al filtrar).
COLORES_FIJOS = {
    "Hidroeléctrica": "#1f77b4", "Solar": "#f2c200", "Eólica": "#7fc8e8",
    "Gas": "#ff7f0e", "Petróleo": "#8c564b", "Carbón": "#3b3b3b",
    "Nuclear": "#9467bd", "Biomasa": "#2ca02c", "Residuos": "#bcbd22",
    "Geotérmica": "#d62728", "Cogeneración": "#e377c2", "Almacenamiento": "#17becf",
    "Otro": "#9e9e9e", "Coque de petróleo": "#c49c94", "Olas y mareas": "#006d77",
    "Sin dato": "#cccccc",
}


def paleta(df):
    """Un color fijo por combustible; si aparece uno nuevo, se asigna otro color."""
    extra = iter(sns.color_palette("husl", 8))
    return {c: COLORES_FIJOS.get(c) or next(extra) for c in sorted(df["combustible"].unique())}


# ----------------------------------------------------------------------------
# GRÁFICOS (reutilizan los de la Parte 3 de la Tarea 3)
# Cada función devuelve una figura, o None si no hay datos suficientes.
# ----------------------------------------------------------------------------
def fig_barras(d, colores):
    """Gráfico 1 (T3): número de centrales por combustible."""
    if d.empty:
        return None
    conteo = d["combustible"].value_counts()
    fig, ax = plt.subplots(figsize=(7, max(3, 0.42 * len(conteo) + 1.2)))
    ax.barh(conteo.index, conteo.values, color=[colores[c] for c in conteo.index])
    ax.invert_yaxis()
    ax.bar_label(ax.containers[0], labels=[fmt(v) for v in conteo.values], padding=3, fontsize=8)
    ax.set_xlim(right=conteo.max() * 1.15)
    ax.set_title("Número de centrales por tipo de combustible", fontweight="bold")
    ax.set_xlabel("Número de centrales")
    ax.set_ylabel("")
    fig.tight_layout()
    return fig


def fig_cajas(d, colores):
    """Gráfico 2 (T3): tamaño de las centrales por combustible (escala log)."""
    d = d[d["capacity_mw"] > 0]
    if d.empty:
        return None
    orden = d.groupby("combustible")["capacity_mw"].median().sort_values(ascending=False).index
    fig, ax = plt.subplots(figsize=(7, max(3, 0.42 * len(orden) + 1.2)))
    sns.boxplot(data=d, x="capacity_mw", y="combustible", order=orden, hue="combustible",
                palette=colores, legend=False, fliersize=2, ax=ax)
    ax.set_xscale("log")
    ax.set_title("¿Qué tan grandes son las centrales de cada tipo?", fontweight="bold")
    ax.set_xlabel("Capacidad de la central (MW, escala logarítmica)")
    ax.set_ylabel("")
    fig.tight_layout()
    return fig


def fig_violin(d):
    """Gráfico 5 (T3): año de entrada en operación según tamaño de la central."""
    d = d.dropna(subset=["commissioning_year", "rango_capacidad"])
    n = d["rango_capacidad"].value_counts()
    rangos = [e for e in ETIQUETAS if n.get(e, 0) >= 5]  # mínimo 5 para dibujar
    if not rangos:
        return None
    d = d[d["rango_capacidad"].isin(rangos)]
    col = dict(zip(ETIQUETAS, sns.color_palette("magma", len(ETIQUETAS))))
    fig, ax = plt.subplots(figsize=(7, 4.6))
    sns.violinplot(data=d, x="rango_capacidad", y="commissioning_year", order=rangos,
                   hue="rango_capacidad", hue_order=rangos, palette=col, inner="quartile",
                   cut=0, legend=False, ax=ax)
    ax.set_xticks(range(len(rangos)))
    ax.set_xticklabels([f"{r}\n({fmt(int(n[r]))} centrales)" for r in rangos], fontsize=8)
    ax.set_title("¿Cuándo entraron en operación las centrales según su tamaño?", fontweight="bold", fontsize=10)
    ax.set_xlabel("Tamaño de la central")
    ax.set_ylabel("Año de entrada en operación")
    fig.tight_layout()
    return fig


def fig_tendencia(d, colores, anio_ini=1980):
    """Gráfico 7 (T3): capacidad nueva por año según tecnología (top 5)."""
    anio_max = int(d["anio_servicio"].max()) if d["anio_servicio"].notna().any() else None
    if anio_max is None or anio_max < anio_ini:
        return None
    top5 = d.groupby("combustible")["capacity_mw"].sum().nlargest(5).index
    d7 = d[d["combustible"].isin(top5) & d["anio_servicio"].between(anio_ini, anio_max)]
    if d7.empty:
        return None
    pivot = (d7.pivot_table(index="anio_servicio", columns="combustible",
                            values="capacity_mw", aggfunc="sum")
             .reindex(np.arange(anio_ini, anio_max + 1)).fillna(0) / 1000)
    suave = pivot.rolling(3, center=True, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(7, 4.6))
    for c in suave.columns:
        ax.plot(suave.index, suave[c], lw=2, marker="o", ms=3, label=c, color=colores[c])
    ax.set_title("Capacidad nueva por año y tipo de central (promedio de 3 años)", fontweight="bold", fontsize=10)
    ax.set_xlabel("Año de entrada en operación")
    ax.set_ylabel("Capacidad nueva (GW por año)")
    ax.legend(title="Combustible (5 con más capacidad)", fontsize=8, title_fontsize=8)
    fig.tight_layout()
    return fig


def fig_mapa(d, colores):
    """Gráfico 8 (T3): ubicación (lat/lon), combustible (color) y capacidad (tamaño)."""
    d = d.dropna(subset=["latitude", "longitude"]).sort_values("capacity_mw")  # grandes encima
    if d.empty:
        return None
    fig, ax = plt.subplots(figsize=(12, 5.8))
    tam = (np.log10(d["capacity_mw"].clip(lower=1)) + 0.5) ** 2 * 6
    ax.scatter(d["longitude"], d["latitude"], s=tam, alpha=0.6,
               color=[colores[c] for c in d["combustible"]], edgecolors="none")
    presentes = d["combustible"].value_counts().index
    handles = [Line2D([], [], marker="o", ls="", color=colores[c], label=c) for c in presentes]
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_title("Dónde están las centrales: color = combustible, tamaño del punto = capacidad",
                 fontweight="bold")
    ax.set_xlabel("Longitud (este–oeste)")
    ax.set_ylabel("Latitud (norte–sur)")
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8,
              title="Combustible")
    fig.tight_layout()
    return fig


def fig_media_mediana():
    """Resultado de la prueba de la T3: Hidroeléctrica vs Solar."""
    etiquetas = ["Promedio", "Central típica (mediana)"]
    hydro = [T3["media_hydro"], T3["mediana_hydro"]]
    solar = [T3["media_solar"], T3["mediana_solar"]]
    x = np.arange(2)
    fig, ax = plt.subplots(figsize=(6, 4))
    b1 = ax.bar(x - 0.2, hydro, 0.4, label="Hidroeléctrica", color="#1f77b4")
    b2 = ax.bar(x + 0.2, solar, 0.4, label="Solar", color="#ff7f0e")
    ax.bar_label(b1, labels=[fmt(v, 1) for v in hydro], padding=2)
    ax.bar_label(b2, labels=[fmt(v, 1) for v in solar], padding=2)
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas)
    ax.set_ylabel("Capacidad por central (MW)")
    ax.set_title("Tamaño de una central: hidroeléctrica vs. solar", fontweight="bold")
    ax.legend()
    ax.set_ylim(0, max(hydro) * 1.15)
    fig.tight_layout()
    return fig


def fig_cantidad_vs_capacidad(df):
    """Hallazgo 1: % de centrales vs % de capacidad por combustible (datos completos)."""
    d = df[df["fuel1"].notna()]
    n = d["combustible"].value_counts()
    cap = d.groupby("combustible")["capacity_mw"].sum()
    t = pd.DataFrame({"plantas": n / n.sum() * 100, "capacidad": cap / cap.sum() * 100}).fillna(0)
    t = t.sort_values("capacidad", ascending=False)
    top = t.head(8)
    resto = t.iloc[8:]
    if len(resto):
        top = pd.concat([top, pd.DataFrame(
            {"plantas": [resto["plantas"].sum()], "capacidad": [resto["capacidad"].sum()]},
            index=[f"Otros ({len(resto)} tipos)"])])
    y = np.arange(len(top))
    fig, ax = plt.subplots(figsize=(7, 5))
    b1 = ax.barh(y - 0.2, top["plantas"], 0.4, label="% del número de centrales", color="#9ecae1")
    b2 = ax.barh(y + 0.2, top["capacidad"], 0.4, label="% de la capacidad total", color="#d6604d")
    ax.bar_label(b1, labels=[f"{fmt(v, 1)} %" for v in top["plantas"]], padding=2, fontsize=8)
    ax.bar_label(b2, labels=[f"{fmt(v, 1)} %" for v in top["capacidad"]], padding=2, fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(top.index)
    ax.invert_yaxis()
    ax.set_xlim(0, max(top.max()) * 1.18)
    ax.set_xlabel("Porcentaje del total mundial")
    ax.set_title("Tener más centrales no significa tener más capacidad", fontweight="bold")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    return fig


def fig_capacidad_por_anio(df):
    """Hallazgo 4: capacidad nueva por año (Parte 1.6 de la T3)."""
    anio_max = int(df["anio_servicio"].max())
    d = df[df["anio_servicio"].between(1950, anio_max)]
    anual = (d.groupby("anio_servicio")["capacity_mw"].sum()
             .reindex(np.arange(1950, anio_max + 1), fill_value=0) / 1000)
    tendencia = anual.rolling(5, center=True, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(anual.index, anual.values, color="#fdae61", marker="o", ms=3, lw=1, label="Cada año")
    ax.plot(tendencia.index, tendencia.values, color="navy", lw=2.5, label="Tendencia (promedio de 5 años)")
    ax.axvspan(2015.5, anio_max + 0.5, color="grey", alpha=0.2)
    ax.text(anio_max + 0.1, ax.get_ylim()[1] * 0.5, "Datos incompletos", fontsize=8,
            color="dimgray", rotation=90, va="center", ha="center")
    ax.set_xlabel("Año de entrada en operación")
    ax.set_ylabel("Capacidad nueva (GW por año)")
    ax.set_title("La capacidad nueva por año creció desde el año 2000", fontweight="bold")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    return fig


def mostrar(fig, vacio="No hay datos suficientes con los filtros actuales."):
    """Dibuja la figura en Streamlit (o un aviso si no hay datos)."""
    if fig is None:
        st.info(vacio)
    else:
        st.pyplot(fig)
        plt.close(fig)


# ----------------------------------------------------------------------------
# CARGA DE DATOS
# ----------------------------------------------------------------------------
df = cargar_datos()
colores = paleta(df)
R = resumen_global(df)
N_TOTAL = len(df)
N_PAISES = df["country_long"].nunique()

# ----------------------------------------------------------------------------
# ENCABEZADO
# ----------------------------------------------------------------------------
st.title("⚡ Centrales eléctricas del mundo: ¿qué tecnologías usan y qué tan grandes son?")
st.markdown(
    f"Análisis de la **Global Power Plant Database** (World Resources Institute): "
    f"**{fmt(N_TOTAL)} centrales** de **{N_PAISES} países**. "
    "Use los filtros de la barra lateral para explorar los datos. "
    "Las secciones *Exploración*, *Visualizaciones* y *Validación* se actualizan con ellos."
)

# ----------------------------------------------------------------------------
# SIDEBAR · FILTROS
# ----------------------------------------------------------------------------
opciones_comb = sorted(df["combustible"].unique())
paises = ["Todos los países"] + sorted(df["country_long"].dropna().unique())
cap_min, cap_max = int(np.floor(df["capacity_mw"].min())), int(np.ceil(df["capacity_mw"].max()))
pasos_cap = sorted({cap_min, cap_max, *[p for p in PASOS_CAPACIDAD if cap_min < p < cap_max]})
anio_min, anio_max_d = int(df["anio_servicio"].min()), int(df["anio_servicio"].max())

# Valores iniciales de los filtros (se fijan una sola vez; el botón los restablece).
VALORES_INICIALES = {
    "f_comb": opciones_comb, "f_pais": paises[0], "f_cap": (cap_min, cap_max),
    "f_anio": (anio_min, anio_max_d), "f_sin_anio": True,
}
for clave, valor in VALORES_INICIALES.items():
    st.session_state.setdefault(clave, valor)


def restablecer_filtros():
    """Devuelve todos los filtros a su valor inicial."""
    for clave, valor in VALORES_INICIALES.items():
        st.session_state[clave] = valor


with st.sidebar:
    st.header("🔎 Filtros")
    st.caption("Cambie los filtros y todo el panel se actualiza.")
    st.button("↺ Restablecer filtros", on_click=restablecer_filtros)

    sel_comb = st.multiselect(
        "Tipo de combustible", opciones_comb, key="f_comb",
        help="Fuente principal de energía de la central. Quite los que no le interesen.",
    )
    sel_pais = st.selectbox("País", paises, key="f_pais")
    sel_cap = st.select_slider(
        "Capacidad de la central (MW)", options=pasos_cap, key="f_cap", format_func=fmt,
        help="MW = megavatios: la potencia máxima de la central. Como pocas centrales son enormes, "
             "los valores del control crecen de forma escalonada (1, 5, 10, 25 … MW).",
    )
    sel_anio = st.slider("Año de entrada en operación", anio_min, anio_max_d, step=1, key="f_anio")
    incl_sin_anio = st.checkbox(
        "Incluir centrales sin año registrado", key="f_sin_anio",
        help="Casi la mitad de las centrales no tiene año en la base de datos.",
    )
    st.divider()
    st.caption("Fuente: WRI · Global Power Plant Database v1.1.0 (2018). "
               "Proyecto académico UNAD · Jesus Alberto Garcia Martinez.")

df_f = filtrar(df, sel_comb, sel_pais, sel_cap, sel_anio, incl_sin_anio)
cap_f = df_f["capacity_mw"]
st.caption(f"Mostrando **{fmt(len(df_f))}** de {fmt(N_TOTAL)} centrales según los filtros activos.")

# Navegación por secciones: st.tabs ejecuta todas las pestañas en cada cambio de filtro;
# con st.radio solo se calcula y dibuja la sección elegida.
seccion = st.radio("Sección", SECCIONES, horizontal=True, label_visibility="collapsed", key="seccion")

# ----------------------------------------------------------------------------
# SECCIÓN 1 · EXPLORACIÓN DE DATOS
# ----------------------------------------------------------------------------
if seccion == SECCIONES[0]:
    st.header("Exploración de datos")
    if df_f.empty:
        st.warning("Ninguna central cumple los filtros elegidos. Amplíe la selección en la barra lateral.")
    else:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Centrales (registros)", fmt(len(df_f)),
                  help="Número de centrales que cumplen los filtros.")
        c2.metric("Capacidad media", f"{fmt(cap_f.mean(), 1)} MW",
                  help="Promedio simple del tamaño de las centrales.")
        std = cap_f.std() if len(cap_f) > 1 else float("nan")
        c3.metric("Desviación estándar", f"{fmt(std, 1)} MW",
                  help="Qué tanto se alejan los tamaños del promedio. "
                       "Un valor alto indica centrales muy distintas entre sí.")
        c4.metric("Capacidad mediana", f"{fmt(cap_f.median(), 1)} MW",
                  help="El valor del medio: la mitad de las centrales es más pequeña y la otra mitad más grande.")
        c5.metric("Capacidad total", f"{fmt(cap_f.sum() / 1000, 1)} GW",
                  help="Suma de todas las centrales. 1 GW = 1.000 MW.")
        if cap_f.mean() > 3 * cap_f.median():
            st.info("💡 El promedio es mucho mayor que la mediana: unas pocas centrales gigantes "
                    "elevan el promedio. La mediana describe mejor a la central típica.")

        st.subheader("Tabla de centrales")
        tabla = (df_f[["name", "country_long", "combustible", "capacity_mw", "anio_servicio"]]
                 .rename(columns={"name": "Central", "country_long": "País",
                                  "combustible": "Combustible", "capacity_mw": "Capacidad (MW)",
                                  "anio_servicio": "Año de operación"})
                 .sort_values("Capacidad (MW)", ascending=False))
        st.dataframe(
            tabla, hide_index=True,
            column_config={
                "Capacidad (MW)": st.column_config.NumberColumn(format="%.1f"),
                "Año de operación": st.column_config.NumberColumn(format="%d"),
            },
        )

# ----------------------------------------------------------------------------
# SECCIÓN 2 · VISUALIZACIONES
# ----------------------------------------------------------------------------
if seccion == SECCIONES[1]:
    st.header("Visualizaciones")
    if df_f.empty:
        st.warning("Ninguna central cumple los filtros elegidos. Amplíe la selección en la barra lateral.")
    else:
        st.caption("Estos gráficos son los de la Tarea 3 (Parte 3), ahora conectados a los filtros.")
        colA, colB = st.columns(2)
        with colA:
            st.subheader("1 · ¿Cuántas centrales hay de cada tipo?")
            mostrar(fig_barras(df_f, colores))
            st.caption("Cada barra cuenta centrales, sin importar su tamaño.")
        with colB:
            st.subheader("2 · ¿Qué tan grandes son?")
            mostrar(fig_cajas(df_f, colores))
            st.caption("La caja marca el rango donde está la mitad de las centrales; "
                       "los puntos son las más grandes. La escala es logarítmica: cada marca vale 10 veces la anterior.")
        colC, colD = st.columns(2)
        with colC:
            st.subheader("3 · ¿Cuándo entraron en operación?")
            mostrar(fig_violin(df_f), "Se necesitan al menos 5 centrales con año registrado por tamaño.")
            st.caption("Las zonas más anchas indican más centrales en esos años. Solo incluye centrales con año registrado.")
        with colD:
            st.subheader("4 · ¿Cómo crece la capacidad por tecnología?")
            mostrar(fig_tendencia(df_f, colores), "No hay centrales con año desde 1980 con estos filtros.")
            st.caption("La caída después de 2015 se debe a que la base es de 2018 y tiene pocas centrales recientes; no indica que se haya dejado de construir.")
        st.subheader("5 · ¿Dónde están las centrales?")
        mostrar(fig_mapa(df_f, colores), "Las centrales filtradas no tienen coordenadas.")
        st.caption("Cada punto es una central; cuanto más grande el punto, mayor su capacidad.")

# ----------------------------------------------------------------------------
# SECCIÓN 3 · VALIDACIÓN ESTADÍSTICA
# ----------------------------------------------------------------------------
if seccion == SECCIONES[2]:
    st.header("Validación estadística")
    st.caption("Resultado obtenido en la Tarea 3 (Parte 1.5) con todas las centrales; "
               "no cambia con los filtros.")
    st.markdown(
        "**Pregunta:** ¿las centrales hidroeléctricas y las solares tienen, en promedio, "
        "el mismo tamaño?  \n"
        "**Cómo se comprobó:** se comparó el tamaño de todas las centrales de cada tipo con una "
        "prueba estadística pensada para contrastar dos grupos (el nombre y los detalles técnicos "
        "están al final de esta sección)."
    )
    v1, v2, v3 = st.columns(3)
    v1.metric("Hidroeléctricas (promedio)", f"{fmt(T3['media_hydro'], 2)} MW", help=f"{fmt(T3['n_hydro'])} centrales")
    v2.metric("Solares (promedio)", f"{fmt(T3['media_solar'], 2)} MW", help=f"{fmt(T3['n_solar'])} centrales")
    v3.metric("Veces más grande", f"{T3['media_hydro'] / T3['media_solar']:.0f}×",
              help="Promedio hidroeléctrico ÷ promedio solar.")
    colV1, colV2 = st.columns([1, 1])
    with colV1:
        mostrar(fig_media_mediana())
    with colV2:
        st.success("**Resultado: la diferencia es clara y no parece obra del azar.**")
        st.markdown(
            "- En promedio, una central hidroeléctrica es unas **14 veces más grande** que una solar.\n"
            "- Si comparamos la central *típica* (la del medio), la brecha es menor: "
            f"**{fmt(T3['mediana_hydro'], 1)} MW** frente a **{fmt(T3['mediana_solar'], 1)} MW**, "
            "porque en ambos grupos abundan las centrales pequeñas.\n"
            "- Dos comprobaciones adicionales llegaron a la misma conclusión.\n"
            "- **Ojo:** la prueba muestra *que* difieren, no *por qué*. Tampoco compara dentro de cada país."
        )
    with st.expander("Ver detalles técnicos de la prueba"):
        st.markdown(
            f"- **Hipótesis nula (H0):** la capacidad media de Hydro es igual a la de Solar. Nivel de significancia α = {T3['alpha']}.\n"
            "- **Prueba usada:** prueba t de Student (versión de Welch) para dos grupos independientes, sobre la capacidad en MW.\n"
            f"- **Estadístico t = {fmt(T3['t'], 4)}**, **valor p = {T3['p']}** → se rechaza H0.\n"
            f"- Levene (igualdad de varianzas): estadístico = {fmt(T3['levene'], 2)}, p = {T3['levene_p']} → varianzas distintas, por eso se usó la corrección de Welch.\n"
            f"- Robustez: t sobre log10(capacidad) = {fmt(T3['t_log'], 3)}; Mann-Whitney U = {fmt(T3['u'])}. Ambas confirman el resultado.\n"
            "- Con muestras tan grandes casi cualquier diferencia sale significativa; "
            "por eso importa más el tamaño de la diferencia que el valor p."
        )

# ----------------------------------------------------------------------------
# SECCIÓN 4 · HALLAZGOS / ACERCA DEL ANÁLISIS (narrativa para no técnicos)
# Las cifras se calculan en resumen_global(); solo la prueba t usa valores fijos de la T3.
# ----------------------------------------------------------------------------
if seccion == SECCIONES[3]:
    st.header("Hallazgos: acerca del análisis")
    st.caption("Esta sección resume los datos completos y no cambia con los filtros.")

    st.subheader("1. ¿Qué analicé?")
    st.markdown(
        f"Revisé una base de datos pública del World Resources Institute con **{fmt(N_TOTAL)} centrales "
        f"eléctricas de {N_PAISES} países**. De cada una sabemos qué combustible usa principalmente "
        "(agua, carbón, gas, sol, viento…), cuánta electricidad puede producir como máximo "
        "(su *capacidad*, en megavatios o MW) y, en poco más de la mitad de los casos, el año en que "
        "entró en operación. La base es de 2018. Quise responder tres preguntas: qué tipos de centrales "
        "hay, qué tan grandes son y cómo ha crecido la capacidad con el tiempo."
    )

    st.subheader("2. ¿Qué encontré?")
    k1, k2, k3 = st.columns(3)
    k1.metric("Carbón: centrales → capacidad", f"{fmt(R['n_carbon'], 1)} % → {fmt(R['cap_carbon'], 1)} %",
              help=f"El carbón es el {fmt(R['n_carbon'], 1)} % de las centrales y aporta el "
                   f"{fmt(R['cap_carbon'], 1)} % de la capacidad total.")
    k2.metric("Centrales de 1.000 MW o más", f"{fmt(R['n_mega'], 1)} % → {fmt(R['cap_mega'], 1)} %",
              help=f"El {fmt(R['n_mega'], 1)} % de las centrales aporta el {fmt(R['cap_mega'], 1)} % de la capacidad total.")
    k3.metric("Capacidad nueva por año (GW)", f"{fmt(R['gw_90s'])} → {fmt(R['gw_0515'])}",
              help=f"Promedio anual de los años 90 ({fmt(R['gw_90s'])} GW) frente a 2005–2015 ({fmt(R['gw_0515'])} GW).")
    colH1, colH2 = st.columns(2)
    with colH1:
        mostrar(fig_cantidad_vs_capacidad(df))
    with colH2:
        mostrar(fig_capacidad_por_anio(df))
    st.markdown(
        f"- **Más centrales no significa más energía.** La hidroeléctrica es el tipo con más centrales ({fmt(R['n_hidro'], 1)} %), "
        f"pero el carbón, con solo {fmt(R['n_carbon'], 1)} % de las centrales, aporta {fmt(R['cap_carbon'], 1)} % de la capacidad. "
        f"Solar y eólica suman {fmt(R['n_solar_eolica'], 1)} % de las centrales y apenas {fmt(R['cap_solar_eolica'], 1)} % de la capacidad.\n"
        f"- **Pocas centrales gigantes concentran buena parte de la capacidad.** Las de 1.000 MW o más son el {fmt(R['n_mega'], 1)} % "
        f"y aportan el {fmt(R['cap_mega'], 1)} %. La central típica es pequeña (mediana de {fmt(R['mediana'], 1)} MW) y el promedio "
        f"({fmt(R['media'], 1)} MW) se infla por las gigantes.\n"
        f"- **Las hidroeléctricas son, en promedio, mucho mayores que las solares** ({fmt(T3['media_hydro'], 1)} frente a {fmt(T3['media_solar'], 1)} MW), "
        f"diferencia que no parece obra del azar. Entre las centrales típicas de cada tipo la brecha es menor ({fmt(T3['mediana_hydro'], 1)} frente a {fmt(T3['mediana_solar'], 1)} MW).\n"
        f"- **La capacidad nueva por año creció**: de unos {fmt(R['gw_90s'])} GW por año en los años 90 a unos {fmt(R['gw_0515'])} GW entre 2005 y 2015, "
        f"con máximo en {R['anio_max']} ({fmt(R['gw_max'], 1)} GW). La caída posterior es muy probablemente un efecto de los datos "
        "(la base es de 2018 y registra pocas centrales recientes) y no un freno real.\n"
        f"- **Las centrales con más capacidad generaron, en general, más electricidad.** Entre las {fmt(R['n_cap_gen'])} centrales "
        f"({fmt(R['pct_cap_gen'])} % del total) que informan su generación de 2016, la relación entre capacidad y generación es fuerte: "
        f"{fmt(R['r_cap_gen'], 2)} en una escala donde 1 sería una relación perfecta y 0, ninguna. Si solo se compara el orden de las centrales, "
        f"de la más pequeña a la más grande, la relación sigue siendo fuerte pero algo menor ({fmt(R['rho_cap_gen'], 2)}), "
        "porque unas pocas centrales gigantes pesan mucho en la cifra principal."
    )

    st.subheader("3. ¿Qué significa?")
    st.markdown(
        "Para saber qué tan importante es una tecnología hay que mirar su capacidad en MW y no contar centrales: "
        "contar centrales hace parecer grande a la solar y la eólica y pequeño al carbón. "
        "Además, la capacidad instalada está concentrada en pocas centrales muy grandes (ojo: capacidad no es lo mismo "
        "que electricidad realmente generada). "
        "El crecimiento por año muestra una asociación en el tiempo, pero estos datos **no permiten saber sus causas** "
        "(demanda, costos, políticas); eso no se analizó.\n\n"
        "El tamaño de una central sirve para anticipar, de forma aproximada, cuánta electricidad produce, pero no para "
        "calcularlo con exactitud: dos centrales del mismo tamaño pueden generar cantidades distintas, porque también "
        "influyen el tipo de central, la demanda y el año. Esta relación describe cómo se comportan los datos; **no demuestra** "
        "que aumentar la capacidad haga subir la generación."
    )

    st.subheader("4. ¿Qué se recomendaría?")
    st.markdown(
        "1. **Comparar tecnologías por capacidad (MW) y no por número de centrales**, y usar la mediana "
        "para describir a la central típica.\n"
        "2. **Tener presentes a las centrales de 1.000 MW o más al evaluar riesgos**, porque concentran más de la mitad "
        "de la capacidad instalada. Estos datos no dicen si necesitan más mantenimiento o respaldo; eso requeriría otro análisis.\n"
        f"3. **Usar esta base como punto de partida para seguir la transición energética**: carbón y gas suman "
        f"{fmt(R['cap_carbon_gas'], 1)} % de la capacidad, mientras que solar y eólica son numerosas pero pequeñas.\n"
        "4. **Usar la capacidad como referencia aproximada de cuánta electricidad puede generar una central, no como "
        f"predicción exacta**, y confirmarlo con datos de generación de más años antes de decidir inversiones: solo "
        f"{fmt(R['n_cap_gen'])} centrales ({fmt(R['pct_cap_gen'])} %) informan su generación de 2016.\n"
        "5. **Antes de decidir, completar el análisis** con datos más recientes, un desglose por país y la "
        f"generación real de energía (no solo la capacidad), pues la base es de 2018 y casi la mitad de las "
        f"centrales ({fmt(R['sin_anio'], 1)} %) no tiene año registrado."
    )

    with st.expander("Limitaciones de los datos"):
        st.markdown(
            f"- El {fmt(R['sin_anio'], 1)} % de las centrales no tiene año de entrada en operación.\n"
            f"- La generación real de electricidad está casi vacía (la de 2016 solo está disponible para el {fmt(R['pct_cap_gen'])} % "
            "de las centrales); por eso se analizó sobre todo la capacidad.\n"
            "- La base solo incluye centrales existentes en 2018 (no las ya retiradas) y la cobertura varía por país.\n"
            "- Algunas centrales binacionales, como Itaipú, aparecen dos veces."
        )
