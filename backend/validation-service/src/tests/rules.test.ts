// validation-service/src/tests/rules.test.ts
import { RulesEngine } from '../rules/RulesEngine';

describe('RulesEngine', () => {
  let rulesEngine: RulesEngine;

  beforeEach(() => {
    rulesEngine = new RulesEngine();
  });

  describe('Amount Limit Validation', () => {
    it('should reject amounts over maximum limit', () => {
      const record = {
        id: '123',
        employee_id: 'EMP001',
        department: 'IT',
        category: 'SUPPLIES',
        amount: 15000,
        currency: 'USD',
        date_of_expense: '2024-01-15',
      };

      const errors = rulesEngine.validateRecord(record);
      expect(errors.length).toBeGreaterThan(0);
      expect(errors[0].field).toBe('amount');
    });

    it('should accept amounts within limit', () => {
      const record = {
        id: '123',
        employee_id: 'EMP001',
        department: 'IT',
        category: 'SUPPLIES',
        amount: 500,
        currency: 'USD',
        date_of_expense: '2024-01-15',
        receipt_number: 'REC001',
      };

      const errors = rulesEngine.validateRecord(record);
      expect(errors.length).toBe(0);
    });
  });

  describe('Date Range Validation', () => {
    it('should reject dates older than 90 days', () => {
      const oldDate = new Date();
      oldDate.setDate(oldDate.getDate() - 100);

      const record = {
        id: '123',
        employee_id: 'EMP001',
        department: 'IT',
        category: 'SUPPLIES',
        amount: 500,
        currency: 'USD',
        date_of_expense: oldDate.toISOString().split('T')[0],
      };

      const errors = rulesEngine.validateRecord(record);
      expect(errors.some(e => e.field === 'date_of_expense')).toBe(true);
    });

    it('should reject future dates', () => {
      const futureDate = new Date();
      futureDate.setDate(futureDate.getDate() + 1);

      const record = {
        id: '123',
        employee_id: 'EMP001',
        department: 'IT',
        category: 'SUPPLIES',
        amount: 500,
        currency: 'USD',
        date_of_expense: futureDate.toISOString().split('T')[0],
      };

      const errors = rulesEngine.validateRecord(record);
      expect(errors.some(e => e.rule === 'no_future_dates')).toBe(true);
    });
  });

  describe('Receipt Requirement', () => {
    it('should require receipt for amounts over $50', () => {
      const record = {
        id: '123',
        employee_id: 'EMP001',
        department: 'IT',
        category: 'SUPPLIES',
        amount: 75,
        currency: 'USD',
        date_of_expense: '2024-01-15',
        receipt_number: '',
      };

      const errors = rulesEngine.validateRecord(record);
      expect(errors.some(e => e.field === 'receipt_number')).toBe(true);
    });
  });
});
