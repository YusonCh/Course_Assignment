<template>
  <div class="agent-status-container">
    <div class="agents-list">
      <div
        v-for="agent in agentList"
        :key="agent.name"
        :class="['agent-item', agent.status]"
      >
        <div class="agent-header">
          <a-spin v-if="agent.status === 'working'" size="small" />
          <CheckCircleOutlined
            v-else-if="agent.status === 'completed'"
            :style="{ color: '#52c41a', fontSize: '16px' }"
          />
          <CloseCircleOutlined
            v-else-if="agent.status === 'failed'"
            :style="{ color: '#ff4d4f', fontSize: '16px' }"
          />
          <span v-else class="agent-icon-placeholder"></span>
          <span class="agent-name">{{ agent.name }}</span>
          <a-tag v-if="agent.status === 'working'" color="processing">Working</a-tag>
          <a-tag v-else-if="agent.status === 'completed'" color="success">Completed</a-tag>
          <a-tag v-else-if="agent.status === 'failed'" color="error">Failed</a-tag>
        </div>
        <div v-if="agent.message" class="agent-message">{{ agent.message }}</div>
        <div v-if="agent.output && agent.status === 'completed'" class="agent-output">
          <a-collapse :bordered="false">
            <a-collapse-panel :key="1" :header="`View ${agent.name} Output`">
              <div class="output-content">
                <pre v-if="agent.outputType === 'code'">{{ agent.output }}</pre>
                <div v-else class="output-text">{{ agent.output }}</div>
              </div>
            </a-collapse-panel>
          </a-collapse>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons-vue'

interface AgentInfo {
  name: string
  status: 'idle' | 'working' | 'completed' | 'failed'
  message?: string
  output?: string
  outputType?: 'text' | 'code'
}

const props = defineProps<{
  agentUpdates?: any[]
}>()

const agentList = ref<AgentInfo[]>([
  { name: 'Project Planner', status: 'idle' },
  { name: 'Code Generator', status: 'idle' },
  { name: 'Code Evaluator', status: 'idle' },
])

const agentNameMap: Record<string, string> = {
  project_planner: 'Project Planner',
  code_generator: 'Code Generator',
  code_evaluator: 'Code Evaluator',
}

watch(
  () => props.agentUpdates,
  (updates) => {
    if (!updates || updates.length === 0) return

    updates.forEach((update: any) => {
      // 优先使用 agent_name（后端直接提供的中文名称），否则通过 role 映射
      const agentName = update.agent_name || agentNameMap[update.agent] || update.agent
      const agent = agentList.value.find((a) => a.name === agentName)

      if (agent) {
        agent.status = update.status
        agent.message = update.message

        if (update.output) {
          agent.output = update.output
          agent.outputType = update.code_type ? 'code' : 'text'
        }
      } else {
        // 如果找不到对应的 agent（可能是新的 agent），创建一个动态的
        console.warn('未知的 Agent:', update.agent || update.agent_name, update)
      }
    })
  },
  { deep: true, immediate: true }
)

defineExpose({
  agentList,
})
</script>

<style scoped>
.agent-status-container {
  padding: 16px;
  background: #f5f5f5;
  border-radius: 8px;
  margin: 16px 0;
}

.agents-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.agent-item {
  padding: 12px;
  background: white;
  border-radius: 6px;
  border-left: 4px solid #d9d9d9;
  transition: all 0.3s;
}

.agent-item.working {
  border-left-color: #1890ff;
  box-shadow: 0 2px 8px rgba(24, 144, 255, 0.2);
}

.agent-item.completed {
  border-left-color: #52c41a;
}

.agent-item.failed {
  border-left-color: #ff4d4f;
}

.agent-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.agent-name {
  font-weight: 500;
  font-size: 14px;
  flex: 1;
}

.agent-icon-placeholder {
  width: 16px;
  height: 16px;
  display: inline-block;
}

.agent-message {
  color: #666;
  font-size: 13px;
  margin-top: 4px;
}

.agent-output {
  margin-top: 12px;
}

.output-content {
  max-height: 300px;
  overflow-y: auto;
}

.output-content pre {
  background: #f5f5f5;
  padding: 12px;
  border-radius: 4px;
  font-size: 12px;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.output-text {
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-wrap: break-word;
}
</style>

