import {apply as panel} from './panel-host.js'
import {apply as agent} from './index.js'
export function apply(ctx, config = {}) {
  return config?.role === 'panel' ? panel(ctx) : agent(ctx)
}
