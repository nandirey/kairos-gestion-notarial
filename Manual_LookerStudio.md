# Manual de Construcción: Dashboard en Looker Studio

Este manual te guiará paso a paso para conectar tu "Base de Datos" (Google Sheets) a **Looker Studio** y crear un Panel de Control profesional para CCA y Asociados.

---

## PASO 1: Conectar la Fuente de Datos
1. Ingresa a [lookerstudio.google.com](https://lookerstudio.google.com/) con tu cuenta de Google del estudio.
2. Haz clic en el botón grande **"+" (Crear)** arriba a la izquierda y elige **Informe (Report)**.
3. Te pedirá que conectes datos. Busca y selecciona el conector **Hojas de cálculo de Google (Google Sheets)**.
4. Busca tu archivo "Sistema CCA y Asociados".
5. En la columna de "Hoja de cálculo", selecciona la pestaña **`EXPEDIENTES`**.
6. Asegúrate de que las casillas "Usar la primera fila como encabezado" y "Incluir celdas ocultas" estén marcadas.
7. Haz clic en el botón azul **Añadir (Add)** abajo a la derecha.

*(Nota: Luego deberás repetir esto desde el menú "Recurso > Gestionar las fuentes de datos añadidas" para agregar las hojas `LEADS` y `PROPUESTAS`).*

---

## PASO 2: Configurar la Estética
1. En el menú derecho, ve a la pestaña **Tema y diseño (Theme and Layout)**.
2. Elige el tema que prefieras. (Recomendado: Tema Oscuro clásico o crear uno personalizado con los azules y dorados de tu logo).

---

## PASO 3: Construir la Página "Operativa"
Toma tu lienzo en blanco y agrega lo siguiente usando el botón **"Añadir un gráfico" (Add a chart)** de la barra superior:

### 1. El Semáforo de la Salud (Gráfico de Anillo)
*   **Tipo de gráfico:** Gráfico de anillo (Donut chart).
*   **Dimensión:** `Estado`.
*   **Métrica:** `Record Count` (Recuento).
*   **Estilo:** Ve a la pestaña Estilo y asigna colores a mano: Verde para "Finalizado", Amarillo para "En Curso", Rojo para "BLOQUEADO".

### 2. Visor de Problemas (Tabla)
*   **Tipo de gráfico:** Tabla simple.
*   **Dimensiones:** `ID_Expediente`, `Cliente`, `Servicio`.
*   **Filtro:** En la barra derecha de Configuración, baja hasta "Filtros", crea uno nuevo que diga: `Incluir -> Estado -> Igual a (=) -> BLOQUEADO`.
*   *Esto hará que la tabla solo te muestre qué expedientes están trabados y necesitan acción urgente.*

### 3. Filtro Global (Control Desplegable)
*   Usa el botón **"Añadir un control" (Add a control)** > **Lista desplegable**.
*   **Campo de control:** `Responsable`.
*   *Esto permite que si alguien selecciona su nombre, todos los gráficos de la página se filtren solo para mostrar sus expedientes.*

---

## PASO 4: Construir la Página "Comercial"
1. Ve al menú superior **"Página" (Page)** > **Nueva página**.
2. Conecta la fuente de datos de `LEADS` y `PROPUESTAS`.
3. Añade Gráficos de Tarjetas (Scorecards) para medir la suma total de la columna `Honorarios` de las Propuestas.
4. Añade un Gráfico Circular de la columna `Origen` de los Leads para saber de dónde llegan los clientes.

---

## PASO 5: Compartir de forma segura
1. Haz clic en el botón azul de **Compartir** arriba a la derecha.
2. Aquí puedes invitar a tus asistentes.
3. Asegúrate de darles permiso de **Solo Lectura (Viewer)** para que puedan ver los números sin poder modificar ni romper la estructura del dashboard.
