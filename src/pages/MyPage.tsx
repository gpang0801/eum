import React from 'react';

const MyPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold mb-8">마이페이지</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4">개인 활동 기록</h2>
          <div className="space-y-3">
            <div className="flex justify-between p-3 bg-gray-50 rounded">
              <span>시뮬레이션 실행</span>
              <span className="font-semibold">12회</span>
            </div>
            <div className="flex justify-between p-3 bg-gray-50 rounded">
              <span>정책 찬성</span>
              <span className="font-semibold">8회</span>
            </div>
            <div className="flex justify-between p-3 bg-gray-50 rounded">
              <span>정책 반대</span>
              <span className="font-semibold">2회</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4">하트 누른 정책</h2>
          <div className="space-y-3">
            <div className="p-3 bg-gray-50 rounded">
              <p className="font-medium">개별소비세법 시행령 개정안</p>
              <p className="text-sm text-gray-600">2025-10-23</p>
            </div>
            <div className="p-3 bg-gray-50 rounded">
              <p className="font-medium">국민건강보험법 시행령 일부개정령안</p>
              <p className="text-sm text-gray-600">2025-09-15</p>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow-md p-6 mt-6">
        <h2 className="text-xl font-semibold mb-4">내 시뮬레이션 이력</h2>
        <div className="space-y-3">
          <div className="p-4 border-b flex justify-between">
            <div>
              <p className="font-medium">개별소비세법 시행령 개정안</p>
              <p className="text-sm text-gray-600">2025-10-25 14:23</p>
            </div>
            <span className="text-green-600 font-semibold">+2,750원</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MyPage;
