import {expect,it,vi} from 'vitest'
import {newTrace} from '../lib/observability/context'

const {connect} = vi.hoisted(()=>({connect:vi.fn(async()=>({query:vi.fn(),release:vi.fn()}))}))
vi.mock('pg',()=>({Pool:class {connect=connect;on(){} }}))
vi.mock('../lib/provider-config',()=>({databaseConnection:()=>undefined}))
import {persistMetric} from '../lib/observability/persist'

it('bounds anonymous rejection writes per minute while preserving owner metrics',async()=>{
  const clock=vi.spyOn(performance,'now').mockReturnValue(100)
  try {
    const trace={...newTrace('/api/chat','POST'),status:429}
    for(let i=0;i<30;i++)expect(await persistMetric(trace,1)).toBe(true)
    expect(await persistMetric(trace,1)).toBe(false)
    expect(await persistMetric({...trace,ownerId:'test-owner'},1)).toBe(true)
    clock.mockReturnValue(60100)
    expect(await persistMetric(trace,1)).toBe(true)
    expect(connect).toHaveBeenCalledTimes(32)
  } finally {clock.mockRestore()}
})
