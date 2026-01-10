// validation-service/src/controllers/ValidationController.ts
import { Request, Response } from 'express';
import { ValidationService } from '../services/ValidationService';
import { RulesEngine } from '../rules/RulesEngine';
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

interface ValidationRequest {
  records: ValidationRecord[];
}

export class ValidationController {
  private validationService: ValidationService;
  private rulesEngine: RulesEngine;

  constructor() {
    this.validationService = new ValidationService();
    this.rulesEngine = new RulesEngine();
  }

  async validateRecords(req: Request, res: Response): Promise<void> {
    try {
      const { records }: ValidationRequest = req.body;

      if (!records || !Array.isArray(records)) {
        res.status(400).json({ error: 'Invalid request: records array required' });
        return;
      }

      logger.info(`Validating ${records.length} records`);

      const results = await Promise.all(
        records.map(async (record) => {
          try {
            const validationResult = await this.validationService.validateRecord(
              record,
              this.rulesEngine
            );
            return validationResult;
          } catch (error) {
            logger.error(`Error validating record ${record.id}:`, error);
            return {
              record_id: record.id,
              is_valid: false,
              errors: [{ field: 'general', message: 'Validation error occurred' }]
            };
          }
        })
      );

      const validCount = results.filter(r => r.is_valid).length;
      const invalidCount = results.length - validCount;

      logger.info(`Validation complete: ${validCount} valid, ${invalidCount} invalid`);

      res.json({
        results,
        summary: {
          total: results.length,
          valid: validCount,
          invalid: invalidCount
        }
      });
    } catch (error) {
      logger.error('Error in validateRecords:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  }

  async getRules(req: Request, res: Response): Promise<void> {
    try {
      const rules = this.rulesEngine.getAllRules();
      res.json({ rules });
    } catch (error) {
      logger.error('Error in getRules:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  }

  async addRule(req: Request, res: Response): Promise<void> {
    try {
      const { name, description, ruleType, parameters, category } = req.body;

      if (!name || !ruleType) {
        res.status(400).json({ error: 'Name and ruleType are required' });
        return;
      }

      this.rulesEngine.addRule({
        name,
        description,
        ruleType,
        parameters: parameters || {},
        isActive: true,
        category: category || null
      });

      res.status(201).json({ message: 'Rule added successfully' });
    } catch (error) {
      logger.error('Error in addRule:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  }
}