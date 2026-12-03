import base64
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
LOGO_PATH = ROOT / "assets" / "images" / "uadeo.webp"
STYLES_PATH = Path(__file__).resolve().parent / "styles" / "about.css"


def render() -> None:
    st.html(STYLES_PATH)

    logo = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")

    st.html(
        f"""
        <article class="about-page">
            <header class="about-heading">
                <h1>Acerca de Atlas Culture</h1>
                <p>Presentación del proyecto académico.</p>
            </header>

            <section class="about-cover">
                <div class="about-logo">
                    <img
                        src="data:image/webp;base64,{logo}"
                        alt="Universidad Autónoma de Occidente"
                    >
                </div>

                <div class="about-academic">
                    <h2>Universidad Autónoma de Occidente</h2>
                    <p>Unidad Regional Los Mochis</p>
                    <p><strong>Carrera:</strong> Ingeniería en Software</p>
                    <p><strong>Asignatura:</strong> Cómputo en la nube</p>
                    <p><strong>Docente:</strong> Dra. Aiblis Susej Herrera Palafox</p>

                    <div class="about-members">
                        <strong>Integrantes:</strong>
                        <p>Andres Fernando Pelaez Cruz</p>
                        <p>Alexis Fabian Villegas Chavez</p>
                    </div>

                    <p class="about-location">
                        Los Mochis, Sinaloa, México · Diciembre de 2026
                    </p>
                </div>
            </section>

            <section class="about-section">
                <h2>Objetivo del proyecto</h2>
                <p>
                    Atlas Culture es una aplicación orientada al análisis
                    y predicción de la afluencia de visitantes a los museos
                    del INAH en México. Su objetivo es facilitar la toma
                    de decisiones mediante el aprovechamiento de datos
                    históricos y modelos predictivos.
                </p>
            </section>

            <section class="about-section">
                <h2>Beneficios</h2>
                <p>
                    La aplicación permite a los administradores de museos
                    e instituciones culturales anticipar la demanda,
                    planificar recursos, organizar al personal y mejorar
                    la atención a los visitantes. También facilita la
                    identificación de temporadas de baja asistencia para
                    promover la participación cultural.
                </p>
            </section>

            <section class="about-section">
                <h2>Desarrollo y resultados</h2>
                <p>
                    El proyecto se desarrolló a partir de datos oficiales
                    del INAH. Se realizó la limpieza y el procesamiento
                    de la información, se construyeron modelos predictivos
                    por museo y estado, se integraron recomendaciones
                    mediante inteligencia artificial y se desplegó la
                    aplicación en la nube.
                </p>

                <div class="about-results">
                    <div class="about-stat">
                        <strong>86.96 %</strong>
                        <span>Exactitud del modelo estatal</span>
                    </div>

                    <div class="about-stat">
                        <strong>110</strong>
                        <span>Museos en el histórico</span>
                    </div>

                    <div class="about-stat">
                        <strong>31</strong>
                        <span>Entidades federativas</span>
                    </div>
                </div>
            </section>

            <section class="about-section">
                <h2>Fuentes y referencias</h2>

                <ul class="about-references">
                    <li>
                        <a href="https://datos.gob.mx/"
                           target="_blank" rel="noopener noreferrer">
                            Plataforma Nacional de Datos Abiertos
                        </a>
                    </li>

                    <li>
                        <a href="https://www.inah.gob.mx/"
                           target="_blank" rel="noopener noreferrer">
                            Instituto Nacional de Antropología e Historia
                        </a>
                    </li>

                    <li>
                        <a href="https://www.datos.gob.mx/dataset/visitantes_museos_abiertos_publico"
                           target="_blank" rel="noopener noreferrer">
                            Conjunto de datos oficial de visitantes a museos
                        </a>
                    </li>
                </ul>
            </section>
        </article>
        """
    )