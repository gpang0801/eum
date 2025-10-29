import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getPolicyList } from '../services/api';

const PolicyListPage: React.FC = () => {
  const [policies, setPolicies] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPolicies = async () => {
      try {
        const data = await getPolicyList();
        setPolicies(data);
      } catch (error) {
        console.error('Error fetching policies:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchPolicies();
  }, []);

  if (loading) {
    return <div className="flex justify-center items-center h-64">로딩중...</div>;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold mb-8">입법예고안 목록</h1>
      
      <div className="space-y-4">
        {policies.map((policy: any) => (
          <Link
            key={policy.id}
            to={`/policies/${policy.policy_id}`}
            className="block bg-white p-6 rounded-lg shadow-md hover:shadow-lg transition"
          >
            <div className="flex justify-between items-start">
              <div className="flex-1">
                <h2 className="text-xl font-semibold mb-2">{policy.title}</h2>
                <p className="text-gray-600 text-sm mb-2">
                  {policy.department} · {policy.category}
                </p>
                <p className="text-gray-500 text-sm">
                  공고일: {policy.announcement_date} | 의견마감: {policy.comment_deadline}
                </p>
              </div>
              <div className="flex gap-4 text-sm">
                <span className="text-green-600">👍 {policy.support_count || 0}</span>
                <span className="text-red-600">👎 {policy.oppose_count || 0}</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
};

export default PolicyListPage;
