/**
 * 6_GeneradorPropuestas.gs
 * 
 * Script para automatizar la creación de presupuestos en PDF a partir de una plantilla
 * de Google Docs.
 */

// ==========================================
// CONFIGURACIÓN (Llenar con tus propios IDs)
// ==========================================
const ID_PLANTILLA_DOC = "PEGAR_AQUI_ID_DEL_GOOGLE_DOC"; 
const ID_CARPETA_PRESUPUESTOS = "PEGAR_AQUI_ID_DE_LA_CARPETA_EN_DRIVE"; 

/**
 * Muestra un mensaje al usuario. Si se ejecuta desde el editor, usa console.log
 */
function mostrarMensaje(mensaje) {
  try {
    SpreadsheetApp.getUi().alert(mensaje);
  } catch(e) {
    console.log(mensaje);
  }
}

/**
 * Agrega un menú a la hoja de Google Sheets para que sea más fácil de usar
 */
function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('CCA y Asociados')
      .addItem('Generar Presupuesto (PDF)', 'generarPresupuestoPDF')
      .addToUi();
}

/**
 * Función principal que lee la fila seleccionada y genera el PDF.
 * Se puede ejecutar desde el menú personalizado en la hoja.
 */
function generarPresupuestoPDF() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const hojaPropuestas = ss.getSheetByName('PROPUESTAS');
  
  if (!hojaPropuestas) {
    mostrarMensaje("No se encontró la hoja PROPUESTAS.");
    return;
  }

  const filaActiva = hojaPropuestas.getActiveCell().getRow();
  
  // Validar que no estemos en encabezados
  if (filaActiva === 1) {
    mostrarMensaje("Por favor, ve al Excel, selecciona una fila de la pestaña PROPUESTAS y vuelve a intentarlo.");
    return;
  }

  const valores = hojaPropuestas.getRange(filaActiva, 1, 1, 10).getValues()[0];
  
  // Extraer variables de la hoja PROPUESTAS (ajustar según el CSV)
  const idPropuesta = valores[0];
  const idLead = valores[1];
  
  if (!idPropuesta) {
    mostrarMensaje("La fila seleccionada está vacía.");
    return;
  }

  const fecha = Utilities.formatDate(new Date(valores[2]), Session.getScriptTimeZone(), "dd/MM/yyyy");
  const servicio = valores[3];
  const honorarios = valores[4];
  const gastos = valores[5];
  const total = valores[6];
  const anticipo = valores[7];
  
  // Buscar el nombre del Lead en la hoja LEADS
  let nombreCliente = buscarNombreLead(idLead);

  // Crear una copia temporal de la plantilla
  const carpetaDestino = DriveApp.getFolderById(ID_CARPETA_PRESUPUESTOS);
  const archivoPlantilla = DriveApp.getFileById(ID_PLANTILLA_DOC);
  
  const nombreArchivoNuevo = "Presupuesto_" + idPropuesta + "_" + nombreCliente;
  const copiaTemporal = archivoPlantilla.makeCopy(nombreArchivoNuevo, carpetaDestino);
  const documento = DocumentApp.openById(copiaTemporal.getId());
  const cuerpo = documento.getBody();
  
  // Reemplazar las etiquetas {{ }}
  cuerpo.replaceText("{{FECHA}}", fecha);
  cuerpo.replaceText("{{NOMBRE_CLIENTE}}", nombreCliente);
  cuerpo.replaceText("{{NOMBRE_SERVICIO}}", servicio);
  cuerpo.replaceText("{{ID_PROPUESTA}}", idPropuesta);
  cuerpo.replaceText("{{HONORARIOS}}", formatearMoneda(honorarios));
  cuerpo.replaceText("{{GASTOS}}", formatearMoneda(gastos));
  cuerpo.replaceText("{{TOTAL}}", formatearMoneda(total));
  cuerpo.replaceText("{{ANTICIPO}}", formatearMoneda(anticipo));
  
  documento.saveAndClose();
  
  // Convertir a PDF
  const blobPDF = copiaTemporal.getAs(MimeType.PDF);
  const archivoPDF = carpetaDestino.createFile(blobPDF);
  
  // Borrar el archivo de Google Docs temporal (nos quedamos solo con el PDF)
  copiaTemporal.setTrashed(true);
  
  // Guardar la URL del PDF en la hoja
  hojaPropuestas.getRange(filaActiva, 10).setValue(archivoPDF.getUrl());
  
  mostrarMensaje("PDF Generado exitosamente: " + archivoPDF.getName());
}

/**
 * Función auxiliar para buscar el nombre en la hoja LEADS
 */
function buscarNombreLead(idLeadBuscado) {
  const hojaLeads = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('LEADS');
  if (!hojaLeads) return "Cliente_Desconocido";
  
  const datos = hojaLeads.getDataRange().getValues();
  for (let i = 1; i < datos.length; i++) {
    if (datos[i][0] === idLeadBuscado) {
      return datos[i][2]; // Columna 3 (índice 2) es Nombre_Completo
    }
  }
  return "Cliente_Desconocido";
}

/**
 * Función auxiliar para dar formato a la moneda (ej. 150000 -> 150.000,00)
 */
function formatearMoneda(numero) {
  if (!numero || isNaN(numero)) return "0,00";
  return Number(numero).toLocaleString('es-AR', { minimumFractionDigits: 2 });
}

