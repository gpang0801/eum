import React from 'react';
import { Link } from 'react-router-dom';

const HomePage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="text-center mb-12">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          입법예고안을 이해하고 시뮬레이션해보세요
        </h1>
        <p className="text-xl text-gray-600">
          정책이 내 삶에 미치는 영향을 직접 계산해보는 시민 참여 플랫폼
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
        <Link
          to="/policies"
          className="bg-white p-6 rounded-lg shadow-md hover:shadow-lg transition"
        >
          <h2 className="text-xl font-semibold mb-2">🏛️ 입법예고</h2>
          <p className="text-gray-600">최신 입법예고안을 확인하고 투표하세요</p>
        </Link>

        <Link
          to="/simulate"
          className="bg-white p-6 rounded-lg shadow-md hover:shadow-lg transition"
        >
          <h2 className="text-xl font-semibold mb-2">📊 시뮬레이션</h2>
          <p className="text-gray-600">정책이 나에게 미치는 영향을 계산하세요</p>
        </Link>

        <Link
          to="/library"
          className="bg-white p-6 rounded-lg shadow-md hover:shadow-lg transition"
        >
          <h2 className="text-xl font-semibold mb-2">📚 라이브러리</h2>
          <p className="text-gray-600">과거 정책과 결과를 비교해보세요</p>
        </Link>
      </div>

      <div className="bg-white rounded-lg shadow-md p-8">
        <h2 className="text-2xl font-bold mb-4">최근 인기 정책</h2>
        <div className="space-y-4">
          <div className="border-b pb-4">
            <h3 className="font-semibold text-lg">개별소비세법 시행령 개정안</h3>
            <p className="text-gray-600 text-sm mb-2">기획재정부 · 세금 · 2025-10-23</p>
            <div className="flex items-center gap-4 text-sm text-gray-500">
              <span>👍 찬성 152</span>
              <span>👎 반대 23</span>
              <span>📊 시뮬레이션 432회</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HomePage;
