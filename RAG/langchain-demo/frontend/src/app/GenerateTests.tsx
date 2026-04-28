import React, { useState } from 'react'

export function GenerateTests() {
  const [query, setQuery] = useState('Get pet by id')
  const [resp, setResp] = useState<any>(null)

  async function run() {
    const body = { user_query: query, swagger_files: ['c:/AI/RAG/api-qa-copilot-poc/backend/data/swagger_petstore.json'], chroma_persist: 'c:/AI/RAG/api-qa-copilot-poc/backend/data/chroma_demo' }
    const r = await fetch('/api/generate-tests', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    const j = await r.json()
    setResp(j)
  }

  return (
    <div style={{padding:20}}>
      <h3>Generate API Tests</h3>
      <input value={query} onChange={e=>setQuery(e.target.value)} style={{width:'80%'}} />
      <button onClick={run} style={{marginLeft:8}}>Run</button>
      <pre style={{whiteSpace:'pre-wrap', marginTop:12}}>{resp ? JSON.stringify(resp, null, 2) : 'No response yet'}</pre>
    </div>
  )
}

export default GenerateTests
