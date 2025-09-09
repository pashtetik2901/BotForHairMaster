import gspread
from oauth2client.service_account import ServiceAccountCredentials


class GoogleSheetsManager:
    def __init__(self, creds_file: str, spreadsheet_id: str):
        self.creds_file = creds_file
        self.spreadsheet_id = spreadsheet_id
        self.client = None
        # self.sheet не храним, чтобы не переключать глобально. Берём лист при каждом запросе.

    def connect(self):
        """Устанавливает соединение с Google Sheets"""
        scope = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(self.creds_file, scope)
        self.client = gspread.authorize(creds)

    def _get_sheet(self, sheet_name: str = None):
        """Вспомогательный метод — получить лист по имени или первый лист, если имя не указан"""
        spreadsheet = self.client.open_by_key(self.spreadsheet_id)
        if sheet_name:
            try:
                return spreadsheet.worksheet(sheet_name)
            except gspread.WorksheetNotFound:
                # Если лист не найден — можно либо вернуть первый лист, либо выбросить ошибку
                # Здесь выбрасываем ошибку, чтобы знать о проблеме
                raise ValueError(f"Лист с именем '{sheet_name}' не найден в таблице.")
        else:
            return spreadsheet.sheet1

    def get_services(self, sheet_name: str = None):
        """Получает список услуг из первой колонки указанного листа"""
        sheet = self._get_sheet(sheet_name)
        return sheet.col_values(1)[1:]  # Пропускаем заголовок

    def get_service_prices(self, service_name: str, sheet_name: str = None):
        """Получает цены и описание для конкретной услуги из указанного листа"""
        sheet = self._get_sheet(sheet_name)
        try:
            cell = sheet.find(service_name)
            row = sheet.row_values(cell.row)

            # Получаем описание из 5-го столбца, если есть
            description = sheet.cell(cell.row, 5).value if len(sheet.row_values(1)) >= 5 else ""

            # Если у услуги только одна цена (например, стрижка)
            if len(row) == 2:
                return {
                    "single_price": row[1],
                    "description": description
                }

            # Если у услуги цены по длинам волос
            headers = sheet.row_values(1)
            prices = {
                "description": description,
                headers[1]: row[1],  # Короткие
                headers[2]: row[2],  # Средние
                headers[3]: row[3]   # Длинные
            }
            return prices
        except gspread.exceptions.CellNotFound:
            return None