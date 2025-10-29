import React from 'react';

const LibraryPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold mb-8">정책 라이브러리</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-3">카테고리별</h2>
          <ul className="space-y-2">
            <li className="text-blue-600 hover:underline cursor-pointer">세금 (24)</li>
            <li className="text-blue-600 hover:underline cursor-pointer">복지 (18)</li>
            <li className="text-blue-600 hover:underline cursor-pointer">교통 (12)</li>
            <li className="text-blue-600 hover:underline cursor-pointer">환경 (8)</li>
          </ul>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-3">최근 정책</h2>
          <ul className="space-y-2">
            <li className="hover:underline cursor-pointer">개별소비세법 시행령 개정안</li>
            <li className="hover:underline cursor-pointer">국민건강보험법 시행령 일부개정령안</li>
            <li className="hover:underline cursor-pointer">부가가치세법 시행령 일부개정령안</li>
          </ul>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-3">인기 정책</h2>
          <ul className="space-y-2">
            <li className="hover:underline cursor-pointer">건강보험료율 조정안 (🔥 432)</li>
            <li className="hover:underline cursor-pointer">LPG 세율 인하안 (🔥 321)</li>
            <li className="hover:underline cursor-pointer">소상공인 지원 정책 (🔥 245)</li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default LibraryPage;
