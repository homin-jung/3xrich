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

export default function Screener() {
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [customSymbols, setCustomSymbols] = useState('')
  const [searchTicker, setSearchTicker] = useState('')
  const [stockDetail, setStockDetail] = useState(null)
  const [searching, setSearching] = useState(false)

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
      </p>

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
                <div><span className="label">현재가</span> {formatNum(stockDetail.currentPrice)}</div>
                <div><span className="label">시가총액</span> {formatNum(stockDetail.marketCap)}</div>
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
                    <td>{formatNum(r.pe)}</td>
                    <td>{formatNum(r.roe)}</td>
                    <td>{formatNum(r.revenueGrowth)}</td>
                    <td>{formatNum(r.marketCap)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <p className="disclaimer">
        점수는 PER·ROE·매출성장·이익률을 단순 가중한 참고용이며, 매수·매도 추천이 아닙니다.
      </p>
    </div>
  )
}
