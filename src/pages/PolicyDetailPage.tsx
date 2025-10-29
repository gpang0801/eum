import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { getPolicy } from '../services/api';

const PolicyDetailPage: React.FC = () => {
  const { policyId } = useParams<{ policyId: string }>();
  const [policy, setPolicy] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPolicy = async () => {
      if (!policyId) return;
      try {
        const data = await getPolicy(policyId);
        setPolicy(data);
      } catch (error) {
        console.error('Error fetching policy:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchPolicy();
  }, [policyId]);

  if (loading) {
    return <div className="flex justify-center items-center h-64">로딩중...</div>;
  }

  if (!policy) {
    return <div className="flex justify-center items-center h-64">정책을 찾을 수 없습니다.</div>;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white rounded-lg shadow-md p-8 mb-6">
        <h1 className="text-3xl font-bold mb-4">{policy.title}</h1>
        <div className="text-gray-600 mb-4">
          <p>{policy.department} · {policy.category}</p>
          <p>공고일: {policy.announcement_date} | 의견마감: {policy.comment_deadline}</p>
        </div>
        
        <div className="flex gap-4 mb-6">
          <button className="bg-green-500 text-white px-6 py-2 rounded hover:bg-green-600">
            👍 찬성 {policy.support_count || 0}
          </button>
          <button className="bg-red-500 text-white px-6 py-2 rounded hover:bg-red-600">
            👎 반대 {policy.oppose_count || 0}
          </button>
        </div>

        <Link
          to={`/simulate/${policyId}`}
          className="bg-primary-500 text-white px-6 py-3 rounded hover:bg-primary-600 inline-block"
        >
          시뮬레이션 시작하기
        </Link>
      </div>

      <div className="bg-white rounded-lg shadow-md p-8">
        <h2 className="text-2xl font-bold mb-4">정책 요약</h2>
        <div className="prose max-w-none">
          <p>{policy.summary}</p>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow-md p-8 mt-6">
        <h2 className="text-2xl font-bold mb-4">전체 내용</h2>
        <div className="prose max-w-none whitespace-pre-wrap">
          {policy.content}
        </div>
      </div>
    </div>
  );
};

export default PolicyDetailPage;
