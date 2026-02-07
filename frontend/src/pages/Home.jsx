import { Link } from 'react-router-dom'
import './Home.css'

export default function Home() {
  return (
    <div className="home">
      <section className="hero">
        <h1>3xrich</h1>
        <p className="tagline">세 배로 부자가 되고 싶다. 수단은 주식 투자.</p>
        <p className="sub">
          주식 투자를 배우고, 가치가 오를 가능성이 있는 종목을 찾아보세요.
        </p>
        <p className="markets-note">한국 주식(KOSPI·KOSDAQ)과 미국 주식만 지원합니다.</p>
      </section>

      <section className="cards">
        <Link to="/learning" className="card link-card">
          <h2>📚 학습</h2>
          <p>PER, ROE, EPS 등 가치 투자에 필요한 지표를 쉽게 배웁니다.</p>
        </Link>
        <Link to="/screener" className="card link-card">
          <h2>📈 종목 분석</h2>
          <p>재무 지표로 종목을 스크리닝하고 점수 순으로 후보를 확인합니다.</p>
        </Link>
      </section>

      <p className="disclaimer">
        ⚠️ 이 프로그램은 교육·학습용이며, 투자 조언이 아닙니다. 투자 책임은 본인에게 있습니다.
      </p>
    </div>
  )
}
