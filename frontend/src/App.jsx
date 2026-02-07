import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Learning from './pages/Learning'
import Screener from './pages/Screener'
import Home from './pages/Home'
import './App.css'

const API = '/api'

export { API }

export default function App() {
  return (
    <BrowserRouter>
      <div className="app">
        <header className="header">
          <NavLink to="/" className="logo">3xrich</NavLink>
          <nav>
            <NavLink to="/" end>홈</NavLink>
            <NavLink to="/learning">학습</NavLink>
            <NavLink to="/screener">종목 분석</NavLink>
          </nav>
        </header>
        <main className="main">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/learning" element={<Learning />} />
            <Route path="/screener" element={<Screener />} />
          </Routes>
        </main>
        <footer className="footer">
          교육·학습 목적입니다. 투자 조언이 아니며, 투자 책임은 본인에게 있습니다.
        </footer>
      </div>
    </BrowserRouter>
  )
}
