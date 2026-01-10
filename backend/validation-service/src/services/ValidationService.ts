// validation-service/src/services/ValidationService.ts
import { RulesEngine, ValidationError } from '../rules/RulesEngine';
import { logger } from '../utils/logger';

interface ValidationRecord {
  id: string;
  employee_id: string;
  department: string;
  category: string;
  amount: number;
  currency: string;
  date_of_expense: string;
  receipt_number?: string;
}

interface ValidationResult {
  record_id: string;
  is_valid: boolean;
  errors: ValidationError[];
}

export class ValidationService {
  async validateRecord(
    record: ValidationRecord,
    rulesEngine: RulesEngine
  ): Promise<ValidationResult> {
    try {
      const errors = rulesEngine.validateRecord(record);

      return {
        record_id: record.id,
        is_valid: errors.length === 0,
        errors: errors
      };
    } catch (error) {
      logger.error(`Error validating record ${record.id}:`, error);
      throw error;
    }
  }
}