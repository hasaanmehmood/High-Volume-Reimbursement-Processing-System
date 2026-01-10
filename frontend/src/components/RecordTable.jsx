

// frontend/src/components/RecordTable.jsx
import React, { useState } from 'react';
import { Check, X } from 'lucide-react';

const RecordTable = ({ records, onApprove }) => {
  const [selectedRecords, setSelectedRecords] = useState(new Set());

  const toggleRecord = (recordId) => {
    const newSelected = new Set(selectedRecords);
    if (newSelected.has(recordId)) {
      newSelected.delete(recordId);
    } else {
      newSelected.add(recordId);
    }
    setSelectedRecords(newSelected);
  };

  const handleApprove = () => {
    if (selectedRecords.size > 0) {
      onApprove(Array.from(selectedRecords));
      setSelectedRecords(new Set());
    }
  };

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="p-4 bg-gray-50 border-b flex justify-between items-center">
        <div>
          <span className="font-semibold">{records.length} Records</span>
          {selectedRecords.size > 0 && (
            <span className="ml-4 text-blue-600">{selectedRecords.size} selected</span>
          )}
        </div>
        {selectedRecords.size > 0 && (
          <button
            onClick={handleApprove}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 flex items-center gap-2"
          >
            <Check size={16} />
            Approve Selected
          </button>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                <input
                  type="checkbox"
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelectedRecords(new Set(records.filter(r => r.status === 'VALID').map(r => r.id)));
                    } else {
                      setSelectedRecords(new Set());
                    }
                  }}
                />
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Employee</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Department</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Category</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Amount</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {records.map(record => (
              <tr key={record.id} className="hover:bg-gray-50">
                <td className="px-6 py-4">
                  {record.status === 'VALID' && (
                    <input
                      type="checkbox"
                      checked={selectedRecords.has(record.id)}
                      onChange={() => toggleRecord(record.id)}
                    />
                  )}
                </td>
                <td className="px-6 py-4">
                  <div className="text-sm font-medium text-gray-900">{record.employee_name}</div>
                  <div className="text-sm text-gray-500">{record.employee_id}</div>
                </td>
                <td className="px-6 py-4 text-sm text-gray-900">{record.department}</td>
                <td className="px-6 py-4 text-sm text-gray-900">{record.category}</td>
                <td className="px-6 py-4 text-sm font-medium text-gray-900">
                  ${record.amount.toLocaleString()}
                </td>
                <td className="px-6 py-4 text-sm text-gray-900">
                  {new Date(record.date_of_expense).toLocaleDateString()}
                </td>
                <td className="px-6 py-4">
                  <StatusBadge status={record.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

const StatusBadge = ({ status }) => {
  const colors = {
    PENDING: 'bg-yellow-100 text-yellow-800',
    VALID: 'bg-green-100 text-green-800',
    INVALID: 'bg-red-100 text-red-800',
    APPROVED: 'bg-blue-100 text-blue-800',
    PAID: 'bg-purple-100 text-purple-800'
  };

  return (
    <span className={`px-2 py-1 text-xs font-semibold rounded-full ${colors[status] || 'bg-gray-100 text-gray-800'}`}>
      {status}
    </span>
  );
};

export default RecordTable;
