import { useState, useEffect } from 'react'
import { API } from '../App'
import './Learning.css'

export default function Learning() {
  const [topics, setTopics] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch(`${API}/learning`)
      .then((r) => r.json())
      .then(setTopics)
      .catch(() => setTopics([]))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="learning"><p className="muted">학습 목차 불러오는 중…</p></div>
  }

  return (
    <div className="learning">
      <h1>주식 투자 학습</h1>
      <p className="intro">가치 투자에 자주 쓰이는 지표를 선택해 읽어보세요.</p>

      <div className="learning-layout">
        <aside className="topic-list">
          {topics.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`topic-btn ${selected?.id === t.id ? 'active' : ''}`}
              onClick={() => setSelected(t)}
            >
              {t.title}
            </button>
          ))}
        </aside>
        <article className="topic-detail">
          {selected ? (
            <>
              <h2>{selected.title}</h2>
              <p className="short">{selected.short}</p>
              <p className="desc">{selected.description}</p>
              <div className="tip good">{selected.good_low}</div>
              <div className="tip caution">{selected.caution}</div>
            </>
          ) : (
            <p className="muted">왼쪽에서 지표를 선택하세요.</p>
          )}
        </article>
      </div>
    </div>
  )
}
