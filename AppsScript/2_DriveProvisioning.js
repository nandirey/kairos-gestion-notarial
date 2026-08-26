/**
 * 2_DriveProvisioning.gs
 * 
 * Funciones para aprovisionar carpetas en Google Drive cuando se crean nuevos expedientes.
 */

// Define aquí el ID de la carpeta raíz "CCA y Asociados - Operaciones / CLIENTES"
const CARPETA_RAIZ_CLIENTES_ID = 'PEGAR_AQUI_EL_ID_DE_LA_CARPETA_EN_DRIVE';

/**
 * Función de prueba para ejecutar manualmente desde el editor de Apps Script.
 * Como `aprovisionarCarpetas` requiere parámetros, si la ejecutas directo con el botón "Ejecutar", 
 * los valores llegan como "undefined". Esta función sirve para probarla con datos simulados.
 */
function probarAprovisionarCarpetas() {
  const idClientePrueba = "CLI-00001";
  const nombreClientePrueba = "Juan Perez";
  const idExpedientePrueba = "EXP-00001";
  const nombreServicioPrueba = "Compraventa";
  
  const url = aprovisionarCarpetas(idClientePrueba, nombreClientePrueba, idExpedientePrueba, nombreServicioPrueba);
  console.log("Prueba exitosa. Carpeta creada en: " + url);
}

/**
 * Crea la estructura de carpetas para un nuevo expediente.
 * @param {string} idCliente 
 * @param {string} nombreCliente 
 * @param {string} idExpediente 
 * @param {string} nombreServicio 
 * @return {string} La URL de la carpeta del expediente creada.
 */
function aprovisionarCarpetas(idCliente, nombreCliente, idExpediente, nombreServicio) {
  try {
    const raizClientes = DriveApp.getFolderById(CARPETA_RAIZ_CLIENTES_ID);
    
    // Buscar o crear carpeta del Cliente
    let nombreCarpetaCliente = idCliente + "_" + nombreCliente;
    let carpetasCliente = raizClientes.searchFolders("title = '" + nombreCarpetaCliente + "'");
    let carpetaCliente;
    
    if (carpetasCliente.hasNext()) {
      carpetaCliente = carpetasCliente.next();
    } else {
      carpetaCliente = raizClientes.createFolder(nombreCarpetaCliente);
    }
    
    // Crear carpeta del Expediente
    let nombreCarpetaExpediente = idExpediente + "_" + nombreServicio;
    let carpetaExpediente = carpetaCliente.createFolder(nombreCarpetaExpediente);
    
    // Crear subcarpetas
    carpetaExpediente.createFolder("1. Entradas");
    carpetaExpediente.createFolder("2. Generados");
    carpetaExpediente.createFolder("3. Finalizados");
    
    return carpetaExpediente.getUrl();
    
  } catch (e) {
    console.error("Error al aprovisionar carpetas en Drive: " + e.message);
    return "";
  }
}
