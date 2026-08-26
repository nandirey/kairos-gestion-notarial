/**
 * 1_GeneradorIDs.gs
 * 
 * Funciones para generar identificadores únicos (IDs) en Google Sheets.
 */

function generarIdCliente() {
  return generarIdBasico('CLIENTES', 'CLI-');
}

function generarIdExpediente() {
  return generarIdBasico('EXPEDIENTES', 'EXP-');
}

/**
 * Función genérica para obtener el próximo ID en una hoja.
 * @param {string} nombreHoja - Nombre de la hoja (ej. 'CLIENTES')
 * @param {string} prefijo - Prefijo del ID (ej. 'CLI-')
 */
function generarIdBasico(nombreHoja, prefijo) {
  const hoja = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(nombreHoja);
  if (!hoja) return prefijo + '00001';
  
  const ultimaFila = hoja.getLastRow();
  if (ultimaFila <= 1) {
    return prefijo + '00001';
  }
  
  const ids = hoja.getRange(2, 1, ultimaFila - 1, 1).getValues();
  let maxIdNum = 0;
  
  for (let i = 0; i < ids.length; i++) {
    let idString = ids[i][0].toString();
    if (idString.startsWith(prefijo)) {
      let numParte = parseInt(idString.replace(prefijo, ''), 10);
      if (!isNaN(numParte) && numParte > maxIdNum) {
        maxIdNum = numParte;
      }
    }
  }
  
  let nuevoNum = maxIdNum + 1;
  let nuevoIdStr = prefijo + ("00000" + nuevoNum).slice(-5);
  return nuevoIdStr;
}
