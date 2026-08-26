/**
 * 4_EventLog.gs
 * 
 * Sistema de auditoría append-only para registrar eventos en la planilla.
 */

/**
 * Registra un evento de forma inmutable.
 * @param {string} idExpediente 
 * @param {string} usuarioActor 
 * @param {string} tipoEvento 
 * @param {string} detalle 
 */
function registrarEvento(idExpediente, usuarioActor, tipoEvento, detalle) {
  const hojaLog = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('EVENT_LOG');
  if (!hojaLog) return;
  
  const fechaHora = new Date();
  const idEvento = generarIdBasico('EVENT_LOG', 'EVT-');
  
  // Hash rudimentario para MVP (idealmente SHA-256)
  const cadenaAHashear = idEvento + fechaHora.toISOString() + idExpediente + usuarioActor + detalle;
  const hashSeguridad = Utilities.base64Encode(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, cadenaAHashear));
  
  hojaLog.appendRow([
    idEvento,
    fechaHora,
    idExpediente,
    usuarioActor,
    tipoEvento,
    detalle,
    hashSeguridad
  ]);
}
