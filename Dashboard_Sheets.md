# Receta: Dashboard Nativo en Google Sheets

Sigue estas instrucciones para armar tu Panel de Control en menos de 5 minutos.

## 1. Preparación
1. Abre tu archivo de Google Sheets "Sistema CCA y Asociados".
2. Haz clic en el botón **"+"** abajo a la izquierda para agregar una nueva hoja (pestaña).
3. Haz doble clic en el nombre de la nueva hoja y nómbrala **`DASHBOARD`**.
4. (*Opcional pero recomendado*): Ve al menú "Ver" > "Mostrar" y desmarca "Líneas de cuadrícula". Esto le dará un fondo blanco limpio que parece un programa real.

## 2. Sección: Salud Operativa (Expedientes)
Párate en las siguientes celdas, escribe el título y pega la fórmula exacta al lado:

*   **Celda B3:** Escribe `Expedientes En Curso:`
*   **Celda C3:** Pega la siguiente fórmula:
    `=COUNTIFS(EXPEDIENTES!F:F, "En Curso")`

*   **Celda B4:** Escribe `Expedientes Bloqueados:`
*   **Celda C4:** Pega la siguiente fórmula:
    `=COUNTIFS(EXPEDIENTES!F:F, "Bloqueado")`

### Alerta de Cuellos de Botella (La Tabla Mágica)
Vamos a hacer que Sheets te muestre automáticamente quién y qué está bloqueado.
*   **Celda B7:** Escribe `🚨 EXPEDIENTES QUE REQUIEREN ATENCIÓN (BLOQUEADOS)`
*   **Celda B8:** Pega la siguiente fórmula mágica:
    `=QUERY(EXPEDIENTES!A:F, "SELECT A, B, C, E WHERE F = 'Bloqueado'", 1)`
    *(Esta fórmula traerá automáticamente el ID, Cliente, Servicio y Escribano Asignado de cualquier expediente que pongas como "Bloqueado" en tu hoja principal).*

## 3. Sección: Salud Comercial (Dinero y Ventas)

*   **Celda F3:** Escribe `Propuestas Aceptadas ($):`
*   **Celda G3:** Pega la siguiente fórmula:
    `=SUMIF(PROPUESTAS!I:I, "Aceptada", PROPUESTAS!E:E)`

*   **Celda F4:** Escribe `Plata en la Calle (Pendiente):`
*   **Celda G4:** Pega la siguiente fórmula:
    `=SUMIF(PROPUESTAS!I:I, "Enviada", PROPUESTAS!E:E)`

*   **Celda F7:** Escribe `Total Leads Registrados:`
*   **Celda G7:** Pega la siguiente fórmula:
    `=COUNTA(LEADS!A:A)-1`

## 4. Diseño y Color
Ahora que tienes los números puros, puedes darle estilo:
1. Pon los títulos en **Negrita**.
2. A las celdas C3 y C4 dales un tamaño de letra grande (ej. 24) y céntralas.
3. A las celdas de dinero (G3 y G4) dales formato de Moneda (el botón de `$`).
4. Puedes pintar la celda de expedientes bloqueados (C4) de color rojo claro, y la de "En Curso" (C3) de verde claro para que resalten visualmente.
