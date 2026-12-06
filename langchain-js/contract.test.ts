import test from 'node:test'
import assert from 'node:assert/strict'
import { Socket } from 'node:net'

process.env.CLIPRELAY_API_KEY = 'fake'
process.env.LANGSMITH_TRACING = 'false'
Socket.prototype.connect = () => { throw new Error('Network disabled') }
const base = 'https://cliprelayai.com/v1'

test('chat binds tools and each tool submits its own payload', async () => {
  const calls: string[] = []
  globalThis.fetch = async (input, init) => {
    const req = new Request(input, init)
    calls.push(req.url)
    assert.equal(req.method, 'POST')
    assert.equal(req.headers.get('authorization'), 'Bearer fake')
    assert.match(req.headers.get('content-type')!, /application\/json/)
    const body = await req.json()
    if (calls.length === 1) {
      assert.equal(body.model, 'deepseek-v4-pro')
      assert.deepEqual(body.messages, [{ role: 'user', content: 'Sunrise' }])
      assert.equal(body.tools.length, 2)
      for (const [i, name] of ['image', 'video'].entries()) {
        const t = body.tools[i]
        assert.equal(t.type, 'function')
        assert.equal(t.function.name, name)
        assert.equal(t.function.parameters.properties.prompt.type, 'string')
        assert.deepEqual(t.function.parameters.required, ['prompt'])
      }
      return Response.json({ choices: [{ index: 0, finish_reason: 'stop',
        message: { role: 'assistant', content: 'hello' } }] })
    }
    assert.deepEqual(body, calls.length === 2
      ? { model: 'seedream-5.5', prompt: 'Sunrise', size: '1024x1024', resolution: '1k', n: 1 }
      : { model: 'seedance-2.5', prompt: 'Sunrise', duration: 5, resolution: '480p', aspect_ratio: '16:9' })
    return Response.json({ id: 'receipt' })
  }
  const { plan, image, video } = await import('./demo.ts')
  assert.equal((await plan('Sunrise')).content, 'hello')
  for (const t of [image, video]) assert.deepEqual(await t.invoke({ prompt: 'Sunrise' }), { id: 'receipt' })
  assert.deepEqual(calls, [base + '/chat/completions', base + '/images/generations', base + '/video/generations'])
})
