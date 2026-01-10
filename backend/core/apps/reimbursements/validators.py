"""
apps/reimbursements/validators.py
Custom validators
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import re


def validate_employee_id(value):
    """Validate employee ID format"""
    pattern = r'^EMP\d{4,6}$'
    if not re.match(pattern, value):
        raise ValidationError(
            _('%(value)s is not a valid employee ID format. Use EMP followed by 4-6 digits.'),
            params={'value': value},
        )


def validate_receipt_number(value):
    """Validate receipt number format"""
    if value and len(value) < 3:
        raise ValidationError(
            _('Receipt number must be at least 3 characters long.')
        )


def validate_file_extension(value):
    """Validate uploaded file extension"""
    import os
    ext = os.path.splitext(value.name)[1]
    valid_extensions = ['.csv', '.xlsx', '.xls']

    if not ext.lower() in valid_extensions:
        raise ValidationError(
            _('Unsupported file extension. Allowed: %(extensions)s'),
            params={'extensions': ', '.join(valid_extensions)},
        )
