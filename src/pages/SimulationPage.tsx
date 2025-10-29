import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { runSimulation } from '../services/api';

const SimulationPage: React.FC = () => {
  const { policyId } = useParams<{ policyId: string }>();
  const [formData, setFormData] = useState({
    lpg_usage_kg: 100,
    user_type: 'vehicle'
  });
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const data = await runSimulation({
        policy_id: policyId || '',
        user_profile: formData
      });
      setResult(data);
    } catch (error) {
      console.error('Error running simulation:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold mb-8">정책 시뮬레이션</h1>

      <div className="bg-white rounded-lg shadow-md p-8 mb-6">
        <h2 className="text-xl font-semibold mb-4">사용자 정보 입력</h2>
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              월간 LPG 사용량 (kg)
            </label>
            <input
              type="number"
              value={formData.lpg_usage_kg}
              onChange={(e) => setFormData({ ...formData, lpg_usage_kg: Number(e.target.value) })}
              className="w-full px-4 py-2 border border-gray-300 rounded-md"
              min="0"
            />
            <p className="text-sm text-gray-500 mt-1">예: 택시기사 평균 100kg/월</p>
          </div>

          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              사용 유형
            </label>
            <select
              value={formData.user_type}
              onChange={(e) => setFormData({ ...formData, user_type: e.target.value })}
              className="w-full px-4 py-2 border border-gray-300 rounded-md"
            >
              <option value="vehicle">차량용</option>
              <option value="household">가정용</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="bg-primary-500 text-white px-6 py-3 rounded hover:bg-primary-700 disabled:opacity-50"
          >
            {loading ? '계산중...' : '시뮬레이션 실행'}
          </button>
        </form>
      </div>

      {result && (
        <div className="bg-white rounded-lg shadow-md p-8">
          <h2 className="text-xl font-semibold mb-4">결과</h2>
          
          <div className="grid grid-cols-3 gap-4 mb-6">
            <div className="text-center p-4 bg-blue-50 rounded">
              <p className="text-sm text-gray-600">현행 세금</p>
              <p className="text-2xl font-bold">{result.baseline_result.total.toLocaleString()}원</p>
            </div>
            <div className="text-center p-4 bg-green-50 rounded">
              <p className="text-sm text-gray-600">개정 세금</p>
              <p className="text-2xl font-bold">{result.reform_result.total.toLocaleString()}원</p>
            </div>
            <div className="text-center p-4 bg-yellow-50 rounded">
              <p className="text-sm text-gray-600">절감액</p>
              <p className="text-2xl font-bold text-green-600">
                {result.delta.total.toLocaleString()}원
              </p>
            </div>
          </div>

          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={result.visualization_data.monthly_comparison}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="baseline" stroke="#8884d8" name="현행" />
                <Line type="monotone" dataKey="reform" stroke="#82ca9d" name="개정" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-6 p-4 bg-gray-50 rounded">
            <p className="text-sm text-gray-700">{result.explanation}</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default SimulationPage;
