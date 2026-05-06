"""
Pandas-based CSV parsing and validation service.
"""

import re
import pandas as pd
from io import StringIO


class CSVService:
    """Service for parsing and validating CSV files."""

    VALID_LANGUAGES = ['AS', 'BN', 'EN', 'GU', 'HI', 'KA', 'ML', 'MR', 'OR', 'PA', 'TA', 'TE', 'UR']

    def __init__(self, csv_file):
        """Initialize with uploaded CSV file."""
        self.csv_file = csv_file
        self.df = None
        self.headers = []
        self.errors = []

    def parse(self):
        """Parse the CSV file and return DataFrame."""
        try:
            content = self.csv_file.read().decode('utf-8-sig')
            self.df = pd.read_csv(StringIO(content))

            self.df.columns = self.df.columns.str.strip()

            self.headers = list(self.df.columns)

            return self.df

        except Exception as e:
            self.errors.append(f"Failed to parse CSV: {str(e)}")
            return None

    def validate_phone(self, phone):
        """Validate and clean phone number."""
        if pd.isna(phone):
            return None

        phone = str(phone).strip()
        phone = re.sub(r'[^\d]', '', phone)

        if len(phone) == 10:
            return f'91{phone}'
        elif len(phone) == 12 and phone.startswith('91'):
            return phone
        elif len(phone) == 11 and phone.startswith('91'):
            return f'9{phone}'
        elif len(phone) == 13 and phone.startswith('91'):
            return phone

        return None

    def validate_recipients(self, phone_column, language_column=None, name_column=None):
        """Validate recipients and return cleaned data."""
        if self.df is None:
            return {'valid': [], 'invalid': [], 'errors': ['No data to validate']}

        valid_recipients = []
        invalid_recipients = []
        errors = []

        for index, row in self.df.iterrows():
            phone = self.validate_phone(row.get(phone_column))

            if not phone:
                invalid_recipients.append({
                    'row': index + 2,
                    'phone': str(row.get(phone_column, '')),
                    'reason': 'Invalid phone number'
                })
                continue

            language = 'EN'
            if language_column and language_column in self.df.columns:
                lang = str(row.get(language_column, 'EN')).strip().upper()
                if lang in self.VALID_LANGUAGES:
                    language = lang

            full_name = ''
            if name_column and name_column in self.df.columns:
                name = row.get(name_column)
                if pd.notna(name):
                    full_name = str(name).strip()

            valid_recipients.append({
                'phone_number': phone,
                'language': language,
                'full_name': full_name
            })

        return {
            'valid': valid_recipients,
            'invalid': invalid_recipients,
            'total_valid': len(valid_recipients),
            'total_invalid': len(invalid_recipients)
        }

    def get_column_preview(self, column, limit=5):
        """Get a preview of values in a column."""
        if self.df is None or column not in self.df.columns:
            return []

        values = self.df[column].dropna().head(limit).tolist()
        return [str(v).strip() for v in values]

    def get_languages_in_csv(self, language_column):
        """Get unique language codes found in the CSV."""
        if self.df is None or language_column not in self.df.columns:
            return []

        languages = self.df[language_column].dropna().str.strip().str.upper().unique()
        return [lang for lang in languages if lang in self.VALID_LANGUAGES]
