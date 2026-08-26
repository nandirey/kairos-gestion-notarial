/**
 * 3_MotorWorkflow.gs
 * 
 * Lógica base para validar transiciones de estado y actualizar métricas.
 */

function validarAvanceNodo(idExpediente, nodoDestino, rolUsuario) {
  // Lógica simplificada: Buscar en CONFIG_NODOS si el rol está autorizado
  const hojaConfig = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('CONFIG_NODOS');
  // Aquí se implementaría la lectura de CONFIG_NODOS para ver si el rolUsuario 
  // coincide con el Rol_Autorizado para ese nodoDestino.
  
  // Retorna true si es válido, o un mensaje de error si está bloqueado
  return true; 
}

function calcularSalud(estado, fechaLimite) {
  if (estado === "BLOQUEADO") return "ROJO";
  if (estado === "FINALIZADO" || estado === "CANCELADO") return "VERDE";
  
  const ahora = new Date();
  const limite = new Date(fechaLimite);
  
  if (ahora > limite) return "ROJO";
  
  // Diferencia en horas
  let diffHoras = (limite - ahora) / (1000 * 60 * 60);
  if (diffHoras < 24) return "AMARILLO";
  
  return "VERDE";
}
