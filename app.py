import sqlite3
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------
# Configuración general
# --------------------------------------------------------------------------
st.set_page_config(page_title="La Gabarra · Centro de coordinación", layout="wide")

DB_PATH = "gestiones.db"

ESTADOS = [
    "Solicitud",
    "Confirmación de envío",
    "Envío confirmado",
    "Entrega confirmada",
]
CATEGORIAS = ["Necesidad de rescatistas", "Necesidad de familiares"]
URGENCIAS = ["Alta", "Media", "Baja"]
URGENCIA_COLOR = {"Alta": "#E5484D", "Media": "#E8A33D", "Baja": "#3FB68B"}
CATEGORIA_COLOR = {"Necesidad de rescatistas": "#4F9DD1", "Necesidad de familiares": "#B48CE8"}

# --------------------------------------------------------------------------
# Estilos (tema oscuro consistente con el resto del proyecto)
# --------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp { background-color: #11151A; color: #F1EEE6; }
    div[data-testid="stMetric"] {
        background-color: #1A2027; border: 1px solid #2E3742;
        border-radius: 10px; padding: 12px 14px;
    }
    .card {
        background-color: #212933; border: 1px solid #2E3742; border-left: 4px solid #3FB68B;
        border-radius: 8px; padding: 10px 12px; margin-bottom: 10px;
    }
    .card-title { font-weight: 700; font-size: 14px; }
    .card-sub { color: #9CA6B1; font-size: 12.5px; margin: 4px 0 8px; }
    .badge {
        display: inline-block; font-size: 10.5px; font-weight: 700; padding: 2px 8px;
        border-radius: 20px; text-transform: uppercase; margin-right: 4px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Base de datos (SQLite: al desplegar la app queda un único archivo
# compartido entre todos los que usen la misma URL publicada)
# --------------------------------------------------------------------------
def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS gestiones (
                id TEXT PRIMARY KEY,
                ubicacion TEXT,
                solicitud TEXT,
                insumo TEXT,
                categoria TEXT,
                urgencia TEXT,
                responsable TEXT,
                estado TEXT,
                cubierto_gabarra INTEGER,
                redirigido INTEGER,
                edificio_destino TEXT,
                responsable_redistribucion TEXT,
                creado TEXT,
                actualizado TEXT
            )
            """
        )
        conn.commit()


def seed_if_empty():
    df = load_gestiones()
    if not df.empty:
        return
    now = datetime.utcnow().isoformat()
    ejemplos = [
        dict(
            id=str(uuid.uuid4()), ubicacion="Sector 4, edificio Los Robles",
            solicitud="Familia atrapada en planta baja, necesitan agua y asistencia médica básica.",
            insumo="Agua potable (bidones)", categoria="Necesidad de familiares", urgencia="Alta",
            responsable="Marcos Díaz", estado="Confirmación de envío",
            cubierto_gabarra=0, redirigido=0, edificio_destino="", responsable_redistribucion="",
            creado=now, actualizado=now,
        ),
        dict(
            id=str(uuid.uuid4()), ubicacion="Puesto de rescate Norte",
            solicitud="Equipo de rescatistas necesita camillas adicionales y guantes.",
            insumo="Camillas y guantes", categoria="Necesidad de rescatistas", urgencia="Media",
            responsable="Yaya Peñaloza", estado="Solicitud",
            cubierto_gabarra=1, redirigido=0, edificio_destino="", responsable_redistribucion="",
            creado=now, actualizado=now,
        ),
    ]
    for g in ejemplos:
        insert_gestion(g)


def load_gestiones() -> pd.DataFrame:
    with get_conn() as conn:
        try:
            return pd.read_sql_query("SELECT * FROM gestiones", conn)
        except Exception:
            return pd.DataFrame()


def insert_gestion(g: dict):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO gestiones VALUES
            (:id, :ubicacion, :solicitud, :insumo, :categoria, :urgencia, :responsable,
             :estado, :cubierto_gabarra, :redirigido, :edificio_destino,
             :responsable_redistribucion, :creado, :actualizado)
            """,
            g,
        )
        conn.commit()


def update_gestion(gid: str, g: dict):
    g = dict(g, id=gid)
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE gestiones SET
                ubicacion=:ubicacion, solicitud=:solicitud, insumo=:insumo, categoria=:categoria,
                urgencia=:urgencia, responsable=:responsable, estado=:estado,
                cubierto_gabarra=:cubierto_gabarra, redirigido=:redirigido,
                edificio_destino=:edificio_destino,
                responsable_redistribucion=:responsable_redistribucion, actualizado=:actualizado
            WHERE id=:id
            """,
            g,
        )
        conn.commit()


def delete_gestion(gid: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM gestiones WHERE id=?", (gid,))
        conn.commit()


def advance_estado(gid: str, nuevo_estado: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE gestiones SET estado=?, actualizado=? WHERE id=?",
            (nuevo_estado, datetime.utcnow().isoformat(), gid),
        )
        conn.commit()


init_db()
seed_if_empty()

# --------------------------------------------------------------------------
# Login simple (nombre, apellido, teléfono, email — sin verificación real)
# --------------------------------------------------------------------------
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.markdown("## La Gabarra")
    st.caption("Centro de coordinación · gestión de insumos")
    st.info("Ingresá tus datos para entrar. Este acceso es solo un registro de contacto, no una verificación real de identidad.")
    with st.form("login_form"):
        col1, col2 = st.columns(2)
        nombre = col1.text_input("Nombre")
        apellido = col2.text_input("Apellido")
        telefono = st.text_input("Teléfono de contacto")
        email = st.text_input("Email")
        submitted = st.form_submit_button("Entrar", type="primary", use_container_width=True)
        if submitted:
            if nombre and apellido and telefono and email and "@" in email:
                st.session_state.user = {
                    "nombre": nombre,
                    "apellido": apellido,
                    "telefono": telefono,
                    "email": email,
                    "full_name": f"{nombre} {apellido}",
                }
                st.rerun()
            else:
                st.error("Completá todos los campos con un email válido.")
    st.stop()

user = st.session_state.user

# --------------------------------------------------------------------------
# Encabezado
# --------------------------------------------------------------------------
top_l, top_r = st.columns([4, 1])
with top_l:
    st.markdown("## La Gabarra")
    st.caption("Centro de coordinación · gestión de insumos")
with top_r:
    st.write(f"👤 {user['full_name']}")
    if st.button("Salir"):
        st.session_state.user = None
        st.rerun()

if st.button("🔄 Actualizar datos"):
    st.rerun()

df = load_gestiones()
abiertas = df[df["estado"] != "Entrega confirmada"] if not df.empty else df

# --------------------------------------------------------------------------
# Panorama + KPIs
# --------------------------------------------------------------------------
st.markdown("### Panorama · gestiones abiertas por urgencia")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Alta", int((abiertas["urgencia"] == "Alta").sum()) if not abiertas.empty else 0)
c2.metric("Media", int((abiertas["urgencia"] == "Media").sum()) if not abiertas.empty else 0)
c3.metric("Baja", int((abiertas["urgencia"] == "Baja").sum()) if not abiertas.empty else 0)
c4.metric("Total abiertas", int(len(abiertas)))

st.markdown("### KPIs · insumos solicitados")
k1, k2 = st.columns(2)
k1.metric("Necesidad de rescatistas", int((abiertas["categoria"] == "Necesidad de rescatistas").sum()) if not abiertas.empty else 0)
k2.metric("Necesidad de familiares", int((abiertas["categoria"] == "Necesidad de familiares").sum()) if not abiertas.empty else 0)

if not abiertas.empty:
    top_insumos = (
        abiertas.assign(insumo_norm=abiertas["insumo"].str.strip().str.lower())
        .groupby("insumo_norm")["insumo"]
        .agg(lambda s: s.iloc[0])
        .to_frame("Insumo")
        .join(abiertas.assign(insumo_norm=abiertas["insumo"].str.strip().str.lower()).groupby("insumo_norm").size().rename("Cantidad"))
        .sort_values("Cantidad", ascending=False)
        .head(6)
        .set_index("Insumo")
    )
    st.bar_chart(top_insumos["Cantidad"])
else:
    st.caption("Todavía no hay insumos cargados.")

st.divider()

# --------------------------------------------------------------------------
# Filtros (sidebar)
# --------------------------------------------------------------------------
st.sidebar.header("Filtros")
f_urgencia = st.sidebar.selectbox("Urgencia", ["Todas"] + URGENCIAS)
f_categoria = st.sidebar.selectbox("Categoría", ["Todas"] + CATEGORIAS)
responsables = ["Todos"] + sorted([r for r in df["responsable"].dropna().unique()]) if not df.empty else ["Todos"]
f_responsable = st.sidebar.selectbox("Responsable", responsables)
f_texto = st.sidebar.text_input("Buscar por ubicación o insumo")

filtrado = df.copy()
if not filtrado.empty:
    if f_urgencia != "Todas":
        filtrado = filtrado[filtrado["urgencia"] == f_urgencia]
    if f_categoria != "Todas":
        filtrado = filtrado[filtrado["categoria"] == f_categoria]
    if f_responsable != "Todos":
        filtrado = filtrado[filtrado["responsable"] == f_responsable]
    if f_texto:
        mask = (
            filtrado["ubicacion"].str.contains(f_texto, case=False, na=False)
            | filtrado["insumo"].str.contains(f_texto, case=False, na=False)
        )
        filtrado = filtrado[mask]

# --------------------------------------------------------------------------
# Formulario de gestión (alta / edición) en un modal
# --------------------------------------------------------------------------
@st.dialog("Gestión")
def gestion_dialog(existing: dict | None = None):
    ubicacion = st.text_input("Ubicación", value=existing["ubicacion"] if existing else "")
    solicitud = st.text_area("Solicitud", value=existing["solicitud"] if existing else "")
    colA, colB = st.columns(2)
    insumo = colA.text_input("Insumo", value=existing["insumo"] if existing else "")
    categoria = colB.selectbox(
        "Categoría", CATEGORIAS,
        index=CATEGORIAS.index(existing["categoria"]) if existing else 0,
    )
    colC, colD = st.columns(2)
    urgencia = colC.selectbox(
        "Urgencia", URGENCIAS,
        index=URGENCIAS.index(existing["urgencia"]) if existing else 1,
    )
    estado = colD.selectbox(
        "Estado", ESTADOS,
        index=ESTADOS.index(existing["estado"]) if existing else 0,
    )
    responsable = st.text_input(
        "Responsable de la gestión",
        value=existing["responsable"] if existing else user["full_name"],
    )
    cubierto = st.checkbox("Insumo ya cubierto en La Gabarra", value=bool(existing["cubierto_gabarra"]) if existing else False)
    redirigido = st.checkbox("Redireccionado a otro edificio", value=bool(existing["redirigido"]) if existing else False)
    edificio_destino, responsable_redist = "", ""
    if redirigido:
        edificio_destino = st.text_input("Edificio de destino", value=existing["edificio_destino"] if existing else "")
        responsable_redist = st.text_input(
            "Responsable de canalizar la redistribución",
            value=existing["responsable_redistribucion"] if existing else "",
        )

    col_save, col_del = st.columns([3, 1])
    if col_save.button("Guardar", type="primary", use_container_width=True):
        if not ubicacion or not solicitud or not insumo or not responsable:
            st.error("Completá ubicación, solicitud, insumo y responsable.")
            return
        now = datetime.utcnow().isoformat()
        data = dict(
            ubicacion=ubicacion, solicitud=solicitud, insumo=insumo, categoria=categoria,
            urgencia=urgencia, responsable=responsable, estado=estado,
            cubierto_gabarra=int(cubierto), redirigido=int(redirigido),
            edificio_destino=edificio_destino, responsable_redistribucion=responsable_redist,
            actualizado=now,
        )
        if existing:
            update_gestion(existing["id"], data)
        else:
            data["id"] = str(uuid.uuid4())
            data["creado"] = now
            insert_gestion(data)
        st.rerun()

    if existing and col_del.button("Eliminar", use_container_width=True):
        delete_gestion(existing["id"])
        st.rerun()


if st.button("➕ Nueva gestión", type="primary"):
    gestion_dialog()

# --------------------------------------------------------------------------
# Tablero kanban
# --------------------------------------------------------------------------
st.markdown("### Tablero")
cols = st.columns(4)
for col, estado in zip(cols, ESTADOS):
    with col:
        subset = filtrado[filtrado["estado"] == estado] if not filtrado.empty else filtrado
        st.markdown(f"**{estado}**  ·  {len(subset) if subset is not None else 0}")
        if subset is None or subset.empty:
            st.caption("Sin gestiones")
            continue
        subset = subset.sort_values(
            by="urgencia", key=lambda s: s.map({"Alta": 0, "Media": 1, "Baja": 2})
        )
        for _, row in subset.iterrows():
            color = URGENCIA_COLOR.get(row["urgencia"], "#3FB68B")
            cat_color = CATEGORIA_COLOR.get(row["categoria"], "#9CA6B1")
            st.markdown(
                f"""
                <div class="card" style="border-left-color:{color}">
                    <div class="card-title">{row['ubicacion']}</div>
                    <div class="card-sub">{row['insumo']}</div>
                    <span class="badge" style="background:{color}22;color:{color}">{row['urgencia']}</span>
                    <span class="badge" style="background:{cat_color}22;color:{cat_color}">{row['categoria'].replace('Necesidad de ', '')}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            if b1.button("Editar", key=f"edit_{row['id']}"):
                gestion_dialog(existing=row.to_dict())
            idx = ESTADOS.index(estado)
            if idx < len(ESTADOS) - 1:
                if b2.button(f"→ {ESTADOS[idx+1]}", key=f"adv_{row['id']}"):
                    advance_estado(row["id"], ESTADOS[idx + 1])
                    st.rerun()

st.divider()
st.caption(
    "Los datos de esta app se guardan en el mismo servidor donde la despliegues: "
    "todos los que abran la URL publicada ven y editan la misma información."
)
