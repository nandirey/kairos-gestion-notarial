/**
 * 5_Triggers.gs
 * 
 * Eventos automáticos que reaccionan a los cambios en la planilla de Google Sheets.
 */

/**
 * IMPORTANTE: Como esta función necesita permisos para crear cosas en Google Drive, 
 * NO podemos usar el nombre reservado "onEdit" (que corre sin permisos avanzados).
 * Debes configurar esta función como un "Disparador Instalable" desde el reloj de arena en el menú izquierdo.
 */
function disparadorAlEditar(e) {
  // Asegurarnos de que el evento 'e' exista (por si se le da a Ejecutar manual por error)
  if (!e) {
    console.error("Esta función se ejecuta automáticamente al editar la hoja, no desde el botón Ejecutar.");
    return;
  }
  
  const hoja = e.source.getActiveSheet();
  const nombreHoja = hoja.getName();
  const filaEditada = e.range.getRow();
  const colEditada = e.range.getColumn();
  
  // Ignorar la fila 1 (encabezados)
  if (filaEditada === 1) return;
  
  // ==========================================
  // AUTOMATIZACIÓN 1: Creación de Expediente
  // ==========================================
  // Si estamos en la hoja EXPEDIENTES y se edita la columna 3 (ID_Servicio), 
  // asumimos que se está creando un expediente nuevo.
  if (nombreHoja === 'EXPEDIENTES' && colEditada === 3) {
    const idExpediente = hoja.getRange(filaEditada, 1).getValue();
    const idCliente = hoja.getRange(filaEditada, 2).getValue();
    const nombreServicio = e.value; 
    
    // Si no hay ID de Expediente o de Cliente, no hacer nada
    if (!idExpediente || !idCliente) return;
    
    // Obtener el nombre del cliente (buscar en hoja CLIENTES)
    const nombreCliente = buscarNombreCliente(idCliente);
    
    // 1. Aprovisionar carpetas en Drive
    const urlCarpeta = aprovisionarCarpetas(idCliente, nombreCliente, idExpediente, nombreServicio);
    
    // 2. Guardar la URL en la columna K (columna 11: Carpeta_Drive_URL)
    // Solo si se logró crear la carpeta
    if (urlCarpeta && urlCarpeta !== "") {
      hoja.getRange(filaEditada, 11).setValue(urlCarpeta);
    }
    
    // 3. Registrar el evento en el Log
    // En triggers instalables a veces getActiveUser no devuelve el email si es cuenta normal de gmail
    // Usamos un fallback genérico por si falla.
    let usuarioActual = "Sistema";
    try {
      usuarioActual = Session.getActiveUser().getEmail() || "Usuario";
    } catch(err) { }

    registrarEvento(idExpediente, usuarioActual, "CREACION", "Se creó el expediente y la carpeta en Drive.");
  }
}

/**
 * Función auxiliar para buscar el nombre del cliente usando su ID
 */
function buscarNombreCliente(idClienteBuscado) {
  const hojaClientes = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('CLIENTES');
  if (!hojaClientes) return "Cliente_Desconocido";
  
  const datos = hojaClientes.getDataRange().getValues();
  // Empezar desde la fila 2 para saltar encabezados
  for (let i = 1; i < datos.length; i++) {
    if (datos[i][0] === idClienteBuscado) {
      return datos[i][2]; // Columna 3 (índice 2) es Nombre_RazonSocial
    }
  }
  return "Cliente_Desconocido";
}

