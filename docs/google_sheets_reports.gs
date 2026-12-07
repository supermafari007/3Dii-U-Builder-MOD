/**
 * 3Dii-U Builder MOD — Receptor de reportes hacia Google Sheets
 *
 * Pasos de configuración (1 minuto, 100% gratis, sin cuenta de usuario para quien reporta):
 * 1. Crea una hoja nueva en Google Sheets (ej. "3Dii-U Builder MOD - Reportes").
 * 2. Ve a Extensiones -> Apps Script.
 * 3. Borra el contenido, pega este código y guarda (Ctrl+S).
 * 4. Clic en "Implementar" -> "Nueva implementación" -> Tipo: "Aplicación web".
 *    - Ejecutar como: "Yo" (tu cuenta)
 *    - Quién tiene acceso: "Cualquier persona"
 * 5. Copia la URL resultante (termina en /exec) y pégala en builder/reports.py -> REPORT_ENDPOINT_URL.
 */

const HEADERS = [
  'Fecha (UTC)',
  'Versión',
  'Sistema Operativo',
  'Título del Juego',
  'Región / Formato',
  'Categoría',
  'Descripción',
  'Contacto',
  'Extracto de Log'
];

function doPost(e) {
  try {
    const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(HEADERS);
      sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold').setBackground('#13223A').setFontColor('#FFFFFF');
      sheet.setFrozenRows(1);
    }
    const data = JSON.parse((e && e.postData && e.postData.contents) ? e.postData.contents : '{}');
    sheet.appendRow([
      data.timestamp || new Date().toISOString(),
      data.version || '',
      data.os || '',
      data.game_title || '',
      data.region_format || '',
      data.category || '',
      data.description || '',
      data.contact || '',
      data.log_excerpt || ''
    ]);
    return ContentService
      .createTextOutput(JSON.stringify({ ok: true }))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService
      .createTextOutput(JSON.stringify({ ok: false, error: String(err) }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
