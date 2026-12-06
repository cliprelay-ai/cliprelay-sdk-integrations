import test from 'node:test'
import assert from 'node:assert/strict'
import { Socket } from 'node:net'

process.env.CLIPRELAY_API_KEY = 'fake'
process.env.LANGSMITH_TRACING = 'false'
Socket.prototype.connect = () => { throw new Error('Network disabled') }
const base = 'https://cliprelayai.com/v1'

function events(claude: boolean, first: boolean) {
  if (!claude) {
    const delta = first ? { tool_calls: [{ index: 0, id: 'c1', type: 'function',
      function: { name: 'double', arguments: '{"n":21}' } }] } : { content: '42' }
    return [
      { choices: [{ index: 0, delta, finish_reason: null }] },
      { choices: [{ index: 0, delta: {}, finish_reason: first ? 'tool_calls' : 'stop' }] },
    ]
  }
  return [
    { type: 'message_start', message: { id: 'm1', model: 'claude-sonnet-5-5', role: 'assistant',
      type: 'message', content: [], usage: { input_tokens: 1, output_tokens: 0 } } },
    { type: 'content_block_start', index: 0, content_block: first
      ? { type: 'tool_use', id: 'c1', name: 'double', input: {} } : { type: 'text', text: '' } },
    { type: 'content_block_delta', index: 0, delta: first
      ? { type: 'input_json_delta', partial_json: '{"n":21}' } : { type: 'text_delta', text: '42' } },
    { type: 'content_block_stop', index: 0 },
    { type: 'message_delta', delta: { stop_reason: first ? 'tool_use' : 'end_turn', stop_sequence: null },
      usage: { output_tokens: 1 } },
    { type: 'message_stop' },
  ]
}

for (const claude of [false, true]) {
  test(claude ? 'Messages tool round trip' : 'Chat Completions tool round trip', async () => {
    let count = 0
    globalThis.fetch = async (input, init) => {
      const req = new Request(input, init)
      const body = await req.json()
      const first = ++count === 1
      assert.equal(req.method, 'POST')
      assert.equal(req.url, base + (claude ? '/messages' : '/chat/completions'))
      assert.match(req.headers.get('content-type')!, /application\/json/)
      assert.equal(req.headers.get(claude ? 'x-api-key' : 'authorization'), claude ? 'fake' : 'Bearer fake')
      if (claude) assert.equal(req.headers.get('anthropic-version'), '2023-06-01')
      assert.equal(body.stream, true)
      assert.equal(body.model, claude ? 'claude-sonnet-5-5' : 'gpt-6.2-sol')
      assert.equal(body.messages[0].role, 'user')
      assert.match(JSON.stringify(body.messages[0].content), /double 21/)
      const t = claude ? body.tools[0] : body.tools[0].function
      assert.equal(t.name, 'double')
      assert.equal((t.input_schema ?? t.parameters).properties.n.type, 'number')
      if (!first) {
        const last = body.messages.at(-1)
        const result = claude ? last.content[0] : last
        assert.equal(claude ? result.tool_use_id : result.tool_call_id, 'c1')
        assert.match(JSON.stringify(result.content), /42/)
      }
      const sse = events(claude, first).map(e => 'data: ' + JSON.stringify(e) + '\n\n').join('')
      return new Response(sse, { headers: { 'Content-Type': 'text/event-stream' } })
    }
    const { run } = await import('./demo.ts')
    let text = ''
    for await (const e of run(claude).fullStream) {
      if (e.type === 'error') throw e.error
      if (e.type === 'text-delta') text += e.text
    }
    assert.equal(text, '42')
    assert.equal(count, 2)
  })
}
