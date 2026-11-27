"""Cadastro local das fazendas usadas na simulacao."""

from agrosmart.models import Farm

MONITORED_FARMS = [
    Farm(
        id="1",
        name="Fazenda Chapadao",
        state="MT",
        crop="Soja",
        latitude=-12.5425,
        longitude=-55.7211,
    ),
    Farm(
        id="2",
        name="Sitio Boa Colheita",
        state="PR",
        crop="Cafe",
        latitude=-23.3103,
        longitude=-51.1628,
    ),
    Farm(
        id="3",
        name="Fazenda Barcelona",
        state="SC",
        crop="Maca",
        latitude=-28.2939,
        longitude=-49.9319,
    ),
    Farm(
        id="4",
        name="Fazenda Vale Irrigado",
        state="PE",
        crop="Uva e manga",
        latitude=-9.3891,
        longitude=-40.5027,
    ),
    Farm(
        id="5",
        name="Fazenda Cerrado Alto",
        state="GO",
        crop="Milho",
        latitude=-17.7923,
        longitude=-50.9192,
    ),
]
