import { useState, useEffect } from 'react'
import { API } from '../App'
import './Screener.css'

function formatNum(v) {
  if (v == null || v === '') return '–'
  if (typeof v === 'number') {
    if (v >= 1e12) return (v / 1e12).toFixed(2) + 'T'
    if (v >= 1e9) return (v / 1e9).toFixed(2) + 'B'
    if (v >= 1e6) return (v / 1e6).toFixed(2) + 'M'
    if (Number.isInteger(v)) return v.toLocaleString()
    return v.toFixed(2)
  }
  return String(v)
}

/** 시가총액: 모두 원으로 표시. US는 usdKrw(당일 일평균)로 달러→원 변환 */
function formatMarketCap(value, market, usdKrw) {
  if (value == null || value === '') return '–'
  if (market === 'US' && (usdKrw == null || usdKrw <= 0)) return '–'
  let num = typeof value === 'number' ? value : Number(value)
  if (Number.isNaN(num)) return '–'
  if (market === 'US') num = num * usdKrw
  if (num >= 1e12) return (num / 1e12).toFixed(1).replace(/\.0$/, '') + '조원'
  if (num >= 1e8) return (num / 1e8).toFixed(1).replace(/\.0$/, '') + '억원'
  if (num >= 1e4) return Math.round(num / 1e4).toLocaleString() + '만원'
  return Math.round(num).toLocaleString() + '원'
}

/** 현재가: 원화 표시 (US일 때 usdKrw 적용) */
function formatPrice(value, market, usdKrw) {
  if (value == null || value === '') return '–'
  if (market === 'US' && (usdKrw == null || usdKrw <= 0)) return '–'
  let num = typeof value === 'number' ? value : Number(value)
  if (Number.isNaN(num)) return '–'
  if (market === 'US') num = num * usdKrw
  return Math.round(num).toLocaleString() + '원'
}

export default function Screener() {
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [customSymbols, setCustomSymbols] = useState('')
  const [searchTicker, setSearchTicker] = useState('')
  const [stockDetail, setStockDetail] = useState(null)
  const [searching, setSearching] = useState(false)
  const [exchangeRate, setExchangeRate] = useState(null) // { usdKrw, date }
  const [aiStatus, setAiStatus] = useState({ model_loaded: false, snapshots_count: 0 })
  const [aiCollecting, setAiCollecting] = useState(false)
  const [aiTraining, setAiTraining] = useState(false)
  const [aiBackfilling, setAiBackfilling] = useState(false)
  const [topReturns, setTopReturns] = useState([])
  const [loadingReturns, setLoadingReturns] = useState(false)

  useEffect(() => {
    fetch(`${API}/exchange-rate`)
      .then((r) => r.json())
      .then((data) => data && data.usdKrw && setExchangeRate(data))
      .catch(() => {})
  }, [])

  useEffect(() => {
    fetch(`${API}/ai/status`).then((r) => r.json()).then(setAiStatus).catch(() => {})
  }, [])

  const runScreen = () => {
    setLoading(true)
    const symbols = customSymbols.trim() ? customSymbols.split(/[\s,]+/).filter(Boolean) : null
    const q = new URLSearchParams()
    if (symbols && symbols.length) q.set('symbols', symbols.join(','))
    fetch(`${API}/screen?${q}`)
      .then((r) => r.json())
      .then(setResults)
      .catch(() => setResults([]))
      .finally(() => setLoading(false))
  }

  const collectData = () => {
    setAiCollecting(true)
    fetch(`${API}/collect`, { method: 'POST' })
      .then((r) => r.json())
      .then(() => fetch(`${API}/ai/status`).then((r) => r.json()).then(setAiStatus))
      .finally(() => setAiCollecting(false))
  }

  const backfill1y = () => {
    if (!confirm('1년치 과거 데이터를 수집합니다. 수 분 걸릴 수 있습니다. 계속할까요?')) return
    setAiBackfilling(true)
    fetch(`${API}/collect/backfill`, { method: 'POST' })
      .then((r) => r.json())
      .then((data) => {
        if (data.error) alert(data.error)
        else alert(`1년치 수집 완료: ${data.backfilled}건 추가, 총 ${data.total_rows}건`)
        fetch(`${API}/ai/status`).then((r) => r.json()).then(setAiStatus)
      })
      .finally(() => setAiBackfilling(false))
  }

  const fetchTopReturns = () => {
    setLoadingReturns(true)
    fetch(`${API}/top-returns?limit=30`)
      .then((r) => r.json())
      .then(setTopReturns)
      .catch(() => setTopReturns([]))
      .finally(() => setLoadingReturns(false))
  }

  const trainAi = () => {
    setAiTraining(true)
    fetch(`${API}/ai/train`, { method: 'POST' })
      .then((r) => r.json())
      .then((data) => {
        if (data.ok) {
          fetch(`${API}/ai/status`).then((r) => r.json()).then(setAiStatus)
          runScreen()
        }
        if (data.error) alert(data.error)
        else if (data.ok) alert('AI 학습 완료. AI 점수가 스크리닝 테이블에 반영됩니다.')
      })
      .finally(() => setAiTraining(false))
  }

  useEffect(() => {
    runScreen()
  }, [])

  const searchStock = () => {
    const t = searchTicker.trim().toUpperCase()
    if (!t) return
    setSearching(true)
    setStockDetail(null)
    fetch(`${API}/stock/${encodeURIComponent(t)}`)
      .then((r) => r.json())
      .then((data) => {
        if (data.error) throw new Error(data.error)
        setStockDetail(data)
      })
      .catch(() => setStockDetail({ error: '데이터를 가져오지 못했습니다.' }))
      .finally(() => setSearching(false))
  }

  return (
    <div className="screener">
      <h1>종목 분석 & 스크리닝</h1>
      <p className="intro">
        재무 지표(PER, ROE, 매출 성장 등)로 점수를 매겨, 가치·성장 관점에서 상대적으로 유리한 종목을 점수 순으로 보여줍니다. (한국·미국 주식만 지원)
        {exchangeRate?.date && (
          <span className="rate-note"> · 미국 주식 원화: 기준일 {exchangeRate.date} (USD/KRW 일평균)</span>
        )}
      </p>

      <section className="top-returns-section card">
        <h2>수익률 상위 종목</h2>
        <p className="muted" style={{ marginBottom: '0.75rem' }}>
          100개 종목(한국·미국 임의 선정) 중 최근 1개월 수익률이 높은 순으로 표시합니다.
        </p>
        <div className="row">
          <button type="button" className="btn" onClick={fetchTopReturns} disabled={loadingReturns}>
            {loadingReturns ? '조회 중…' : '수익률 상위 조회'}
          </button>
        </div>
        {topReturns.length > 0 && (
          <div className="table-wrap" style={{ marginTop: '1rem' }}>
            <table className="screen-table">
              <thead>
                <tr>
                  <th>순위</th>
                  <th>시장</th>
                  <th>심볼</th>
                  <th>종목명</th>
                  <th>1개월 수익률</th>
                  <th>시가총액</th>
                </tr>
              </thead>
              <tbody>
                {topReturns.map((r, i) => (
                  <tr key={r.symbol}>
                    <td>{i + 1}</td>
                    <td><span className="market-badge">{r.market || '–'}</span></td>
                    <td><strong>{r.symbol}</strong></td>
                    <td>{r.shortName || r.symbol}</td>
                    <td><span className={r.return_1m >= 0 ? 'return-up' : 'return-down'}>{r.return_1m != null ? `${r.return_1m}%` : '–'}</span></td>
                    <td>{formatMarketCap(r.marketCap, r.market, exchangeRate?.usdKrw)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="search-one card">
        <h2>종목 한 건 조회</h2>
        <div className="row">
          <input
            className="input"
            placeholder="예: AAPL, MSFT (미국) / 005930.KS, 051910.KQ (한국)"
            value={searchTicker}
            onChange={(e) => setSearchTicker(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && searchStock()}
          />
          <button type="button" className="btn" onClick={searchStock} disabled={searching}>
            {searching ? '조회 중…' : '조회'}
          </button>
        </div>
        {stockDetail && (
          <div className="stock-detail-result">
            {stockDetail.error ? (
              <p className="error">{stockDetail.error}</p>
            ) : (
              <div className="detail-grid">
                <div><span className="label">시장</span> {stockDetail.market || '–'}</div>
                <div><span className="label">종목명</span> {stockDetail.longName || stockDetail.shortName || stockDetail.symbol}</div>
                <div><span className="label">섹터</span> {stockDetail.sector || '–'}</div>
                <div><span className="label">현재가</span> {formatPrice(stockDetail.currentPrice, stockDetail.market, exchangeRate?.usdKrw)}</div>
                <div><span className="label">시가총액</span> {formatMarketCap(stockDetail.marketCap, stockDetail.market, exchangeRate?.usdKrw)}</div>
                <div><span className="label">PER</span> {formatNum(stockDetail.pe)}</div>
                <div><span className="label">EPS</span> {formatNum(stockDetail.eps)}</div>
                <div><span className="label">ROE (%)</span> {formatNum(stockDetail.roe)}</div>
                <div><span className="label">매출 성장률 (%)</span> {formatNum(stockDetail.revenueGrowth)}</div>
                <div><span className="label">부채비율</span> {formatNum(stockDetail.debtToEquity)}%</div>
                <div><span className="label">이익률 (%)</span> {formatNum(stockDetail.profitMargins)}</div>
              </div>
            )}
          </div>
        )}
      </section>

      <section className="ai-section card">
        <h2>AI 주식 학습</h2>
        <p className="muted" style={{ marginBottom: '0.75rem' }}>
          하루 전 데이터를 수집하거나, 1년치 과거 데이터를 한 번에 수집해 AI가 PER·ROE·매출성장 등으로 향후 수익률을 학습합니다. 학습 기간은 1년치로 할 수 있습니다.
        </p>
        <div className="row">
          <span className="ai-status">
            수집 스냅샷: <strong>{aiStatus.snapshots_count}</strong>건
            {aiStatus.model_loaded && <span className="model-badge">모델 로드됨</span>}
          </span>
          <button type="button" className="btn" onClick={collectData} disabled={aiCollecting}>
            {aiCollecting ? '수집 중…' : '오늘 수집'}
          </button>
          <button type="button" className="btn" onClick={backfill1y} disabled={aiBackfilling} title="1년치 과거 일봉 수집">
            {aiBackfilling ? '1년 수집 중…' : '1년치 수집'}
          </button>
          <button type="button" className="btn btn-ghost" onClick={trainAi} disabled={aiTraining}>
            {aiTraining ? '학습 중…' : 'AI 학습'}
          </button>
        </div>
      </section>

      <section className="screen-section card">
        <h2>스크리닝 (점수 순)</h2>
        <div className="row">
          <input
            className="input"
            placeholder="심볼 입력 (쉼표 구분, 비우면 한국·미국 기본 종목)"
            value={customSymbols}
            onChange={(e) => setCustomSymbols(e.target.value)}
          />
          <button type="button" className="btn" onClick={runScreen} disabled={loading}>
            {loading ? '분석 중…' : '다시 분석'}
          </button>
        </div>

        {results.length === 0 && !loading && (
          <p className="muted">결과가 없거나 데이터를 불러오는 중입니다. 잠시 후 다시 시도하세요.</p>
        )}

        {results.length > 0 && (
          <div className="table-wrap">
            <table className="screen-table">
              <thead>
                <tr>
                  <th>순위</th>
                  <th>시장</th>
                  <th>심볼</th>
                  <th>종목명</th>
                  <th>점수</th>
                  {aiStatus.model_loaded && <th>AI점수</th>}
                  <th>PER</th>
                  <th>ROE(%)</th>
                  <th>매출성장(%)</th>
                  <th>시가총액</th>
                </tr>
              </thead>
              <tbody>
                {results.map((r, i) => (
                  <tr key={r.symbol}>
                    <td>{i + 1}</td>
                    <td><span className="market-badge">{r.market || '–'}</span></td>
                    <td><strong>{r.symbol}</strong></td>
                    <td>{r.shortName || r.symbol}</td>
                    <td><span className="score">{r.score ?? '–'}</span></td>
                    {aiStatus.model_loaded && <td><span className="ai-score">{r.ai_score ?? '–'}</span></td>}
                    <td>{formatNum(r.pe)}</td>
                    <td>{formatNum(r.roe)}</td>
                    <td>{formatNum(r.revenueGrowth)}</td>
                    <td>{formatMarketCap(r.marketCap, r.market, exchangeRate?.usdKrw)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <p className="disclaimer">
        점수는 PER·ROE·매출성장·이익률을 단순 가중한 참고용이며, AI 점수는 수집된 과거 데이터 학습 기반 참고용입니다. 매수·매도 추천이 아닙니다.
      </p>
    </div>
  )
}
