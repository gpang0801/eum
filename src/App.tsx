import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import PolicyListPage from './pages/PolicyListPage';
import PolicyDetailPage from './pages/PolicyDetailPage';
import SimulationPage from './pages/SimulationPage';
import MyPage from './pages/MyPage';
import LibraryPage from './pages/LibraryPage';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/policies" element={<PolicyListPage />} />
          <Route path="/policies/:policyId" element={<PolicyDetailPage />} />
          <Route path="/simulate/:policyId" element={<SimulationPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="/mypage" element={<MyPage />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
