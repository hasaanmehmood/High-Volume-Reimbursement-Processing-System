// validation-service/src/rules/RulesEngine.ts
import { logger } from '../utils/logger';

export interface ValidationRule {
  name: string;
  description: string;
  ruleType: string;
  parameters: Record<string, any>;
  isActive: boolean;
  category: string | null;
}

export interface ValidationError {
  field: string;
  message: string;
  rule: string;
}

export class RulesEngine {
  private rules: Map<string, ValidationRule>;

  constructor() {
    this.rules = new Map();
    this.initializeDefaultRules();
  }

  private initializeDefaultRules(): void {
    // Amount limits
    this.addRule({
      name: 'max_amount_limit',
      description: 'Maximum amount per reimbursement',
      ruleType: 'amount_limit',
      parameters: { maxAmount: 10000 },
      isActive: true,
      category: null
    });

    this.addRule({
      name: 'travel_max_amount',
      description: 'Maximum travel reimbursement',
      ruleType: 'amount_limit',
      parameters: { maxAmount: 5000 },
      isActive: true,
      category: 'TRAVEL'
    });

    this.addRule({
      name: 'meals_max_amount',
      description: 'Maximum meals reimbursement',
      ruleType: 'amount_limit',
      parameters: { maxAmount: 100 },
      isActive: true,
      category: 'MEALS'
    });

    // Date validations
    this.addRule({
      name: 'expense_date_range',
      description: 'Expense must be within last 90 days',
      ruleType: 'date_range',
      parameters: { maxDaysAgo: 90 },
      isActive: true,
      category: null
    });

    this.addRule({
      name: 'no_future_dates',
      description: 'Expense date cannot be in the future',
      ruleType: 'future_date_check',
      parameters: {},
      isActive: true,
      category: null
    });

    // Receipt requirements
    this.addRule({
      name: 'receipt_required_over_50',
      description: 'Receipt required for amounts over $50',
      ruleType: 'receipt_requirement',
      parameters: { minAmount: 50 },
      isActive: true,
      category: null
    });

    // Department limits
    this.addRule({
      name: 'it_department_supplies_limit',
      description: 'IT department supplies limit',
      ruleType: 'department_category_limit',
      parameters: {
        department: 'IT',
        category: 'SUPPLIES',
        maxAmount: 1000
      },
      isActive: true,
      category: 'SUPPLIES'
    });

    logger.info(`Initialized ${this.rules.size} validation rules`);
  }

  addRule(rule: ValidationRule): void {
    this.rules.set(rule.name, rule);
    logger.info(`Added rule: ${rule.name}`);
  }

  getRule(name: string): ValidationRule | undefined {
    return this.rules.get(name);
  }

  getAllRules(): ValidationRule[] {
    return Array.from(this.rules.values());
  }

  getActiveRules(category?: string): ValidationRule[] {
    return this.getAllRules().filter(rule => {
      if (!rule.isActive) return false;
      if (category && rule.category && rule.category !== category) return false;
      return true;
    });
  }

  validateRecord(record: any): ValidationError[] {
    const errors: ValidationError[] = [];
    const applicableRules = this.getActiveRules(record.category);

    for (const rule of applicableRules) {
      const ruleErrors = this.applyRule(rule, record);
      errors.push(...ruleErrors);
    }

    return errors;
  }

  private applyRule(rule: ValidationRule, record: any): ValidationError[] {
    try {
      switch (rule.ruleType) {
        case 'amount_limit':
          return this.validateAmountLimit(rule, record);

        case 'date_range':
          return this.validateDateRange(rule, record);

        case 'future_date_check':
          return this.validateFutureDate(rule, record);

        case 'receipt_requirement':
          return this.validateReceiptRequirement(rule, record);

        case 'department_category_limit':
          return this.validateDepartmentCategoryLimit(rule, record);

        default:
          logger.warn(`Unknown rule type: ${rule.ruleType}`);
          return [];
      }
    } catch (error) {
      logger.error(`Error applying rule ${rule.name}:`, error);
      return [];
    }
  }

  private validateAmountLimit(rule: ValidationRule, record: any): ValidationError[] {
    const { maxAmount } = rule.parameters;

    if (record.amount > maxAmount) {
      return [{
        field: 'amount',
        message: `Amount exceeds maximum limit of ${maxAmount}`,
        rule: rule.name
      }];
    }

    return [];
  }

  private validateDateRange(rule: ValidationRule, record: any): ValidationError[] {
    const { maxDaysAgo } = rule.parameters;
    const expenseDate = new Date(record.date_of_expense);
    const today = new Date();
    const daysAgo = Math.floor((today.getTime() - expenseDate.getTime()) / (1000 * 60 * 60 * 24));

    if (daysAgo > maxDaysAgo) {
      return [{
        field: 'date_of_expense',
        message: `Expense date is older than ${maxDaysAgo} days`,
        rule: rule.name
      }];
    }

    return [];
  }

  private validateFutureDate(rule: ValidationRule, record: any): ValidationError[] {
    const expenseDate = new Date(record.date_of_expense);
    const today = new Date();

    if (expenseDate > today) {
      return [{
        field: 'date_of_expense',
        message: 'Expense date cannot be in the future',
        rule: rule.name
      }];
    }

    return [];
  }

  private validateReceiptRequirement(rule: ValidationRule, record: any): ValidationError[] {
    const { minAmount } = rule.parameters;

    if (record.amount >= minAmount && !record.receipt_number) {
      return [{
        field: 'receipt_number',
        message: `Receipt required for amounts over ${minAmount}`,
        rule: rule.name
      }];
    }

    return [];
  }

  private validateDepartmentCategoryLimit(rule: ValidationRule, record: any): ValidationError[] {
    const { department, category, maxAmount } = rule.parameters;

    if (record.department === department &&
        record.category === category &&
        record.amount > maxAmount) {
      return [{
        field: 'amount',
        message: `${department} department ${category} expenses cannot exceed ${maxAmount}`,
        rule: rule.name
      }];
    }

    return [];
  }
}