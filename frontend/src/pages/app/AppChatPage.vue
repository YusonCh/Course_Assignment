<template>
  <div class="app-chat-page">
    <div class="header-bar">
      <div class="header-left">
        <h1 class="app-name">{{ appInfo?.appName || 'Website Generator' }}</h1>
        <a-tag v-if="appInfo?.codeGenType" color="blue" class="code-gen-type-tag">
          {{ formatCodeGenType(appInfo.codeGenType) }}
        </a-tag>
      </div>
      <div class="header-right">
        <a-button type="default" @click="showAppDetail">App Details</a-button>
        <a-button
          type="primary"
          ghost
          @click="downloadCode"
          :loading="downloading"
          :disabled="!isOwner"
        >
          Download Code
        </a-button>
      </div>
    </div>

    <div class="main-content">
      <!-- Real-time generation status display area -->
      <div v-if="isGenerating || currentStatus.agentUpdates.length > 0" class="status-section">
        <div class="status-header">
          <h3>Generation Status</h3>
        </div>
        <div class="status-content">
          <AgentStatus
            v-if="currentStatus.agentUpdates.length > 0"
            :agent-updates="currentStatus.agentUpdates"
            class="agent-status-section"
          />
          <div v-else-if="isGenerating" class="status-loading">
            <a-spin size="small" />
            <span>AI is thinking...</span>
          </div>
        </div>
      </div>

      <div class="preview-section">
        <div class="preview-header">
          <h3>Generated Website Preview</h3>
          <div class="preview-actions">
            <a-button v-if="previewUrl" type="link" @click="openInNewTab">Open in New Tab</a-button>
          </div>
        </div>
        <div class="preview-content">
          <div v-if="isGenerating" class="preview-generating">
            <a-spin size="large" />
            <p>Website is being generated, please wait...</p>
          </div>
          <div v-else-if="previewUrl && !previewLoadError && hasGeneratedCode" class="preview-iframe-wrapper">
            <iframe 
              :src="previewUrl" 
              class="preview-iframe"
              @load="onPreviewLoad"
              @error="onPreviewError"
            ></iframe>
          </div>
          <div v-else class="preview-placeholder">
            <iframe
              :src="previewPlaceholderUrl"
              class="preview-iframe preview-placeholder-iframe"
              title="Code not generated yet, please provide requirements"
            ></iframe>
          </div>
        </div>
      </div>
    </div>

    <a-modal v-model:open="appDetailVisible" title="App Details" @ok="appDetailVisible = false">
      <a-descriptions v-if="appInfo" bordered>
        <a-descriptions-item label="App Name">{{ appInfo.appName }}</a-descriptions-item>
        <a-descriptions-item label="Code Type">{{ formatCodeGenType(appInfo.codeGenType) }}</a-descriptions-item>
        <a-descriptions-item label="Created Time">{{ formatTime(appInfo.createTime) }}</a-descriptions-item>
        <a-descriptions-item label="Initial Description" :span="3">{{ appInfo.initPrompt }}</a-descriptions-item>
      </a-descriptions>
    </a-modal>

  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, nextTick, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { message } from 'ant-design-vue'
import { useLoginUserStore } from '@/stores/loginUser'
import {
  getAppVoById,
  chatToGenCode,
  downloadAppCode,
  getPreviewPath,
} from '@/api/appController'
import { listAppChatHistory } from '@/api/chatHistoryController'
import AgentStatus from '@/components/AgentStatus.vue'

const route = useRoute()
const loginUserStore = useLoginUserStore()

// 使用字符串类型的 appId，避免大整数精度丢失
const appId = route.params.id as string
const appInfo = ref<API.AppVO | null>(null)
const previewPlaceholderUrl = '/preview-placeholder.html'

const getAppOwnerId = () => appInfo.value?.userId ?? appInfo.value?.user?.id

// 简化权限检查：由于系统已移除用户系统，所有人都是所有者
const isOwner = computed(() => {
  // 如果没有应用信息，等待加载
  if (!appInfo.value) {
    return false
  }
  // 系统已移除用户系统，所有人都可以使用所有应用
  return true
})

const messages = ref<
  Array<{
    type: 'user' | 'ai'
    content: string
    loading?: boolean
    agentUpdates?: any[]
  }>
>([])

// 当前生成状态（用于实时展示）
const currentStatus = ref<{
  agentUpdates: any[]
  message?: string
}>({
  agentUpdates: [],
})

const userInput = ref('')
const isGenerating = ref(false)
const downloading = ref(false)
const previewUrl = ref('')
const previewLoadError = ref(false)
const appDetailVisible = ref(false)

// 判断是否已经生成了代码
const hasGeneratedCode = computed(() => {
  // 如果有预览URL且没有加载错误，认为有代码
  if (previewUrl.value && !previewLoadError.value) {
    return true
  }
  
  // 如果是Vue项目，只要后端文件生成完毕（通过 SSE done 事件或轮询获取到了 previewUrl），就认为生成了
  // 此时前端可能通过 SSE done 事件设置了 previewUrl，但 previewUrl 可能还没加载出来 iframe
  // 但只要 previewUrl 有值，就不应该显示 loading
  if (appInfo.value?.codeGenType === 'vue_project' && previewUrl.value) {
    return true
  }

  // 如果有历史消息且包含用户消息和AI回复（不是只有初始欢迎消息）
  const userMessages = messages.value.filter(m => m.type === 'user')
  const aiMessages = messages.value.filter(m => m.type === 'ai' && m.content && !m.loading)
  // 至少有一条用户消息和一条AI回复，且AI回复不是初始欢迎消息
  if (userMessages.length > 0 && aiMessages.length > 0) {
    // 检查AI消息是否包含代码相关的内容（不是欢迎消息）
    const hasCodeContent = aiMessages.some(m => {
      const content = m.content.toLowerCase()
      // 排除初始欢迎消息的特征
      return !content.includes('我是你的') && 
             !content.includes('web前端开发助手') &&
             !content.includes('可以帮你构建') &&
             (content.includes('<!doctype') || 
              content.includes('<html') || 
              content.includes('代码') ||
              content.length > 200) // 如果内容很长，可能是代码
    })
    
    // 如果是HTML模式，直接通过消息内容判断
    if (appInfo.value?.codeGenType !== 'vue_project') {
    return hasCodeContent
  }
    
    // 修正：如果是Vue项目，仅仅有消息内容是不够的，必须要有 previewUrl 才算真正生成完毕并构建成功
    // 否则会一直显示“生成中”的 loading 状态
    if (hasCodeContent && previewUrl.value) {
    return true
  }
  }
  
  // 特殊情况：如果 Vue 项目构建失败（previewUrl 一直为空），但 SSE 已经结束（isGenerating=false），
  // 且有代码内容，此时应该显示 placeholder 或错误提示，而不是一直转圈。
  // 我们可以增加一个判断：如果 !isGenerating 且有代码内容，也认为生成结束（虽然可能没预览）
  if (!isGenerating.value && userMessages.length > 0 && aiMessages.length > 0) {
     return true
  }

  return false
})

const loadingHistory = ref(false)
const hasMoreHistory = ref(false)
const lastCreateTime = ref<string | null>(null)

const formatCodeGenType = (type: string) => {
  const map: Record<string, string> = {
    HTML: 'HTML',
    html: 'HTML',
    MULTI_FILE: 'Multi-File',
    multi_file: 'Multi-File',
    VUE_PROJECT: 'Vue Project',
    vue_project: 'Vue Project',
    html_sample_commerce: 'E-commerce Template',
    html_sample_enterprise: 'Enterprise Website',
    html_sample_portfolio: 'Portfolio',
  }
  return map[type] || type
}

const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

const loadAppInfo = async () => {
  try {
    const res = await getAppVoById({ id: appId })
    if (res.data.code === 0 && res.data.data) {
      appInfo.value = res.data.data
      
      // 调试信息：检查应用和用户ID
      console.log('应用信息加载完成:', {
        appId: appInfo.value.id,
        appUserId: appInfo.value.userId,
        appUserIdType: typeof appInfo.value.userId,
        loginUserId: loginUserStore.loginUser.id,
        loginUserIdType: typeof loginUserStore.loginUser.id,
        isOwner: isOwner.value
      })
      
      // 如果应用有代码生成类型，尝试获取预览路径
      // 这样可以避免在已有代码的情况下重新生成
      if (appInfo.value.codeGenType) {
        console.log('应用有代码生成类型，尝试获取预览路径')
        try {
          const res = await getPreviewPath({ appId })
          if (res.data.code === 0 && res.data.data) {
            // 先设置预览URL，但不设置错误状态
            // 如果文件不存在，iframe 加载时会触发 onPreviewError
            previewUrl.value = res.data.data + `?t=${Date.now()}`
            previewLoadError.value = false
            console.log('从应用信息设置预览URL:', previewUrl.value)
          }
        } catch (error) {
          console.error('获取预览路径失败：', error)
          previewUrl.value = ''
          previewLoadError.value = false
        }
      } else {
        // 如果应用没有代码生成类型（新建项目），清空预览URL
        previewUrl.value = ''
        previewLoadError.value = false
      }
    }
  } catch (error) {
    console.error('Failed to load app information:', error)
    message.error('Failed to load app information')
  }
}

const loadHistory = async () => {
  if (!appId) return

  loadingHistory.value = true
  try {
    const res = await listAppChatHistory({
      appId,
      pageSize: 10,
      lastCreateTime: lastCreateTime.value || undefined,
    })

    if (res.data.code === 0 && res.data.data) {
      const chatHistoryList = res.data.data.records || []
      const historyMessages = chatHistoryList.map((item: API.ChatHistory) => ({
        type: item.messageType as 'user' | 'ai',
        content: item.message,
      }))

      if (lastCreateTime.value) {
        messages.value = [...historyMessages, ...messages.value]
      } else {
        messages.value = historyMessages
      }

      hasMoreHistory.value = chatHistoryList.length >= 10
      if (chatHistoryList.length > 0) {
        lastCreateTime.value = chatHistoryList[chatHistoryList.length - 1].createTime
      }

      await nextTick()
      
      // 历史消息加载完成后，如果有代码生成类型但还没有预览URL，再次尝试获取
      // 这样可以确保即使历史消息为空或历史消息中没有检测到代码，也能显示已生成的预览
      if (appInfo.value?.codeGenType && !previewUrl.value) {
        console.log('应用有代码生成类型但还没有预览URL，尝试获取预览路径')
        try {
          const res = await getPreviewPath({ appId })
          if (res.data.code === 0 && res.data.data) {
            previewUrl.value = res.data.data + `?t=${Date.now()}`
            previewLoadError.value = false
            console.log('从历史消息加载后设置预览URL:', previewUrl.value)
          }
        } catch (error) {
          console.error('获取预览路径失败：', error)
        }
      }
      
      // 如果没有历史消息且有初始提示词，检查是否已经有生成的代码
      // 如果已经有预览URL，需要等待iframe加载完成（成功或失败）后再判断是否自动生成
      console.log('检查自动生成条件:', {
        chatHistoryLength: chatHistoryList.length,
        hasInitPrompt: !!appInfo.value?.initPrompt,
        hasPreviewUrl: !!previewUrl.value,
        appInfo: appInfo.value
      })
      
      // 如果预览URL存在但没有历史消息，主动检查文件是否真的存在
      // 如果文件不存在，即使预览URL有值，也应该触发自动生成
      if (previewUrl.value && chatHistoryList.length === 0 && appInfo.value?.initPrompt) {
        console.log('预览URL已存在，主动检查文件是否真的存在')
        try {
          // 移除可能存在的旧时间戳，添加新的时间戳以避免浏览器缓存 404 响应
          // 如果浏览器之前缓存了该文件的 404 状态（例如文件尚未生成时），不加时间戳会导致误判文件不存在
          const baseUrl = previewUrl.value.replace(/\?t=\d+$/, '')
          const testUrl = `${baseUrl}?check=${Date.now()}`
          console.log('检查文件是否存在:', testUrl)
          const response = await fetch(testUrl, { method: 'HEAD', cache: 'no-store' })
          if (!response.ok) {
            console.log('预览文件不存在（HTTP ' + response.status + '），清空预览URL以触发自动生成')
            previewLoadError.value = true
            previewUrl.value = '' // 清空预览URL，触发自动生成
          } else {
            console.log('预览文件存在，不需要自动生成')
            previewLoadError.value = false // 明确标记文件存在，阻止自动生成
          }
        } catch (error) {
          console.log('检查预览文件失败，清空预览URL以触发自动生成:', error)
          previewLoadError.value = true
          previewUrl.value = '' // 清空预览URL，触发自动生成
        }
      }
      
      // 只有在以下条件都满足时才自动生成：
      // 1. 没有历史消息
      // 2. 有初始提示词
      // 3. 没有预览URL（说明代码还未生成），或者预览URL存在但加载失败（说明文件不存在）
      // 自动生成条件：无历史记录 + 有初始提示词 + (无预览URL 或 预览URL加载失败)
      const shouldAutoGenerate = chatHistoryList.length === 0 && 
                                  appInfo.value?.initPrompt && 
                                  (!previewUrl.value || (previewUrl.value && previewLoadError.value))
      
      console.log('自动生成条件检查:', {
        chatHistoryLength: chatHistoryList.length,
        hasInitPrompt: !!appInfo.value?.initPrompt,
        hasPreviewUrl: !!previewUrl.value,
        previewLoadError: previewLoadError.value,
        previewUrlValue: previewUrl.value,
        shouldAutoGenerate: shouldAutoGenerate,
        appInfo: appInfo.value
      })
      
      if (shouldAutoGenerate) {
        console.log('✅ 满足自动生成条件，开始生成代码')
        await nextTick()
        await new Promise(resolve => setTimeout(resolve, 500))
        await autoGenerateInitialCode()
      } else {
        console.log('❌ 不满足自动生成条件，跳过', {
          noHistory: chatHistoryList.length === 0,
          hasInitPrompt: !!appInfo.value?.initPrompt,
          hasPreviewUrl: !!previewUrl.value,
          previewLoadError: previewLoadError.value,
          previewUrlValue: previewUrl.value,
          reason: chatHistoryList.length > 0 ? 'History exists' 
                : previewUrl.value && !previewLoadError.value ? 'Code already generated (preview URL exists and loaded successfully)' 
                : !appInfo.value?.initPrompt ? 'No initial prompt' 
                : 'Unknown reason'
        })
      }
    }
  } catch (error) {
    console.error('加载历史消息失败：', error)
  } finally {
    loadingHistory.value = false
  }
}

const loadMoreHistory = async () => {
  await loadHistory()
}

const autoGenerateInitialCode = async () => {
  if (!appInfo.value?.initPrompt || isGenerating.value) {
    console.log('autoGenerateInitialCode: 条件不满足', {
      hasInitPrompt: !!appInfo.value?.initPrompt,
      isGenerating: isGenerating.value
    })
    return
  }

  // 系统已移除用户系统，所有人都可以生成代码
  if (!appInfo.value) {
    console.log('autoGenerateInitialCode: 应用信息未加载，取消生成')
    return
  }

  const initPrompt = appInfo.value.initPrompt
  userInput.value = initPrompt
  
  // 延迟一下，确保界面已渲染
  await nextTick()
  await new Promise(resolve => setTimeout(resolve, 500))
  
  // 确保应用信息已加载
  if (!appInfo.value) {
    console.log('autoGenerateInitialCode: 应用信息未加载，等待...')
    await nextTick()
    await new Promise(resolve => setTimeout(resolve, 300))
  }
  
  console.log('autoGenerateInitialCode: 准备发送消息', {
    isOwner: isOwner.value,
    initPrompt: initPrompt.substring(0, 50) + '...'
  })
  
  // 自动发送消息
  await sendMessage()
}

const sendMessage = async () => {
  if (!userInput.value.trim() || isGenerating.value) {
    return
  }
  
  // 系统已移除用户系统，所有人都可以发送消息
  if (!isOwner.value) {
    // 如果应用信息还未加载，等待一下
    if (!appInfo.value) {
      console.log('应用信息未加载，等待...')
      await new Promise(resolve => setTimeout(resolve, 500))
    }
    // 如果还是false，记录警告但继续（可能是响应式延迟）
    if (!isOwner.value) {
      console.warn('isOwner为false，但允许继续发送（系统已移除用户限制）')
    }
  }

  const userMessage = userInput.value.trim()
  userInput.value = ''

  messages.value.push({
    type: 'user',
    content: userMessage,
  })

  messages.value.push({
    type: 'ai',
    content: '',
    loading: true,
    agentUpdates: [],
  })
  
  // 重置当前状态
  currentStatus.value.agentUpdates = []
  currentStatus.value.message = undefined

  await nextTick()

  isGenerating.value = true

  try {
    const eventSource = await chatToGenCode({
      appId,
      message: userMessage,
    })

    let aiResponse = ''
    const agentUpdates: any[] = []
    const lastMessage = messages.value[messages.value.length - 1]
    
    // 添加超时保护：如果30分钟内没有完成，自动重置状态
    let timeoutId: NodeJS.Timeout | null = null
    const setupTimeout = () => {
      timeoutId = setTimeout(() => {
        console.warn('代码生成超时（30分钟），自动重置状态')
        if (isGenerating.value) {
          eventSource.close()
          isGenerating.value = false
          const lastMsg = messages.value[messages.value.length - 1]
          if (lastMsg && lastMsg.type === 'ai') {
            lastMsg.loading = false
            if (!lastMsg.content) {
              lastMsg.content = 'Generation timeout, please try again'
            }
          }
          message.error('Generation timeout, please try again')
        }
      }, 30 * 60 * 1000) // 30分钟超时
    }
    setupTimeout()

    eventSource.onmessage = (event) => {
      try {
        // 解析消息
        let updateData
        try {
          updateData = JSON.parse(event.data)
        } catch {
          // 如果直接解析失败，可能是包装在 data.d 中（旧格式）
          try {
            const wrapper = JSON.parse(event.data)
            if (wrapper.d) {
              try {
                updateData = JSON.parse(wrapper.d)
              } catch {
                // wrapper.d 可能是字符串形式的 JSON
                updateData = JSON.parse(wrapper.d)
              }
            } else {
              updateData = wrapper
            }
          } catch {
            console.warn('无法解析消息:', event.data)
            return
          }
        }

        // 处理多 Agent 更新
        if (updateData.type === 'agent_update') {
          const agentData = updateData.data
          if (agentData) {
            agentUpdates.push(agentData)
            
            // 更新当前状态（用于实时展示）
            currentStatus.value.agentUpdates = [...agentUpdates]
            if (agentData.message) {
              currentStatus.value.message = agentData.message
            }
            
            if (lastMessage && lastMessage.type === 'ai') {
              lastMessage.agentUpdates = [...agentUpdates]
              lastMessage.loading = agentData.status === 'working' || agentData.status === 'progress'
              
              // 构建消息内容摘要
               const currentAgent = agentData.agent || 'System'
               const statusText = agentData.status === 'working' ? 'Working' 
                 : agentData.status === 'completed' ? 'Completed'
                 : agentData.status === 'failed' ? 'Failed'
                 : agentData.status === 'progress' ? 'In Progress' : ''
              
              if (agentData.message) {
                lastMessage.content = `**${currentAgent}** (${statusText}): ${agentData.message}`
              }
              
              // 如果是代码输出，添加到内容中（但不影响 Agent 状态显示）
              if (agentData.code_type && agentData.code) {
                // 代码会在预览中显示，这里只记录状态
                console.log(`收到 ${agentData.code_type} 代码`)
              }
            }
          }
        } else if (updateData.type === 'heartbeat') {
          // 处理心跳包，保持连接活跃（不显示给用户）
          console.debug('收到心跳包，连接保持中...')
        } else if (updateData.type === 'error') {
          if (lastMessage && lastMessage.type === 'ai') {
             lastMessage.content = `Error: ${updateData.message || 'Generation failed'}`
            lastMessage.loading = false
          }
        } else if (updateData.type === 'complete') {
          if (lastMessage && lastMessage.type === 'ai') {
            lastMessage.loading = false
          }
        } else if (updateData.d) {
          // 兼容旧格式（纯文本流）
          aiResponse += updateData.d
          if (lastMessage && lastMessage.type === 'ai') {
            lastMessage.content = aiResponse
            lastMessage.loading = false
          }
        }
      } catch (e) {
        console.error('解析SSE消息失败：', e, event.data)
      }
    }

    eventSource.addEventListener('done', () => {
      // 清除超时
      if (timeoutId) {
        clearTimeout(timeoutId)
        timeoutId = null
      }
      
      eventSource.close()
      const lastMessage = messages.value[messages.value.length - 1]
      if (lastMessage && lastMessage.type === 'ai') {
        lastMessage.loading = false
      }
      
      // 生成完成后，延迟清空状态展示
      setTimeout(() => {
        currentStatus.value.agentUpdates = []
        currentStatus.value.message = undefined
      }, 3000) // 3秒后清空状态

      setTimeout(async () => {
        // 重新加载应用信息，获取最新的状态
        await loadAppInfo()
        // 代码生成完成后，重新获取预览URL
        // 等待一下确保后端文件已生成
        setTimeout(async () => {
          if (appInfo.value?.codeGenType) {
            try {
              console.log('代码生成完成，获取预览路径，appId:', appId, 'codeGenType:', appInfo.value.codeGenType)
              const res = await getPreviewPath({ appId })
              console.log('预览路径API响应:', res.data)
              if (res.data.code === 0 && res.data.data) {
                previewUrl.value = res.data.data + `?t=${Date.now()}`
                previewLoadError.value = false
                console.log('设置预览URL:', previewUrl.value)
              } else {
                console.warn('预览路径API返回失败:', res.data)
                previewUrl.value = ''
                previewLoadError.value = true
              }
            } catch (error) {
              console.error('获取预览路径失败：', error)
              previewUrl.value = ''
              previewLoadError.value = true
            }
          }
        }, 2000) // 等待2秒确保后端文件已生成
        isGenerating.value = false
      }, 1000)
    })

    eventSource.onerror = (error) => {
      console.error('SSE connection error:', error)
      // 清除超时
      if (timeoutId) {
        clearTimeout(timeoutId)
        timeoutId = null
      }
      eventSource.close()
      isGenerating.value = false
      const lastMessage = messages.value[messages.value.length - 1]
      if (lastMessage && lastMessage.type === 'ai') {
        lastMessage.loading = false
        if (!lastMessage.content) {
          lastMessage.content = 'Generation failed, please try again'
        }
      }
      message.error('Generation failed, please try again')
    }
  } catch (error) {
    console.error('Failed to send message:', error)
    isGenerating.value = false
    const lastMessage = messages.value[messages.value.length - 1]
    if (lastMessage && lastMessage.type === 'ai') {
      lastMessage.loading = false
      lastMessage.content = 'Generation failed, please try again'
    }
    message.error('Failed to send message')
  }
}

const downloadCode = async () => {
  if (!isOwner.value) {
    message.warning('You can only download applications you created')
    return
  }

  downloading.value = true
  try {
    const res = await downloadAppCode({ appId })
    const blob = new Blob([res.data], { type: 'application/zip' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${appId}.zip`
    link.click()
    window.URL.revokeObjectURL(url)
    message.success('Download successful')
  } catch (error) {
    console.error('下载失败：', error)
    message.error('Download failed')
  } finally {
    downloading.value = false
  }
}

const showAppDetail = () => {
  appDetailVisible.value = true
}

const openInNewTab = () => {
  if (previewUrl.value) {
    window.open(previewUrl.value, '_blank')
  }
}

const onPreviewLoad = () => {
  // 延迟检查 iframe 内容，因为跨域情况下可能无法立即访问
  setTimeout(() => {
    const iframe = document.querySelector('.preview-iframe') as HTMLIFrameElement
    if (iframe) {
      try {
        // 尝试访问 iframe 内容（可能因跨域失败）
        const iframeDoc = iframe.contentDocument || iframe.contentWindow?.document
        if (iframeDoc) {
          // 如果能访问，检查是否是错误页面
          const bodyText = iframeDoc.body?.innerText || ''
          if (bodyText.includes('404') || bodyText.includes('Not Found') || bodyText.includes('error')) {
            previewLoadError.value = true
          } else {
            previewLoadError.value = false
          }
        } else {
          // 跨域情况下，无法访问内容，假设加载成功
          // 但如果之前有错误标记，保持错误状态
          // 这里我们假设跨域加载是成功的（因为浏览器没有阻止）
        }
      } catch (e) {
        // 跨域访问被阻止，这是正常的，不设置错误
        // 但如果之前有错误标记，保持错误状态
      }
    }
  }, 1000)
}

const onPreviewError = () => {
  // iframe 加载失败，设置错误状态
  // 这样自动生成逻辑可以在判断时知道文件不存在
  previewLoadError.value = true
  console.log('Preview URL loading failed, file may not exist')
}

onMounted(async () => {
  console.log('=== AppChatPage onMounted 开始 ===')
  console.log('初始状态:', {
    appId: appId,
    loginUserId: loginUserStore.loginUser.id,
    loginUser: loginUserStore.loginUser
  })
  
  // 强制刷新登录用户信息，确保是最新的
  console.log('开始获取登录用户信息...')
  await loginUserStore.fetchLoginUser()
  
  console.log('登录用户信息获取完成:', {
    id: loginUserStore.loginUser.id,
    idType: typeof loginUserStore.loginUser.id,
    userName: loginUserStore.loginUser.userName,
    userRole: loginUserStore.loginUser.userRole,
    fullUser: loginUserStore.loginUser
  })
  
  // 确保登录用户信息完全加载
  await nextTick()
  
  // 加载应用信息
  console.log('开始加载应用信息...')
  await loadAppInfo()
  
      console.log('应用信息加载完成:', {
        appId: appInfo.value?.id,
        appUserId: getAppOwnerId(),
        appUserIdType: typeof getAppOwnerId(),
        loginUserId: loginUserStore.loginUser.id,
        loginUserIdType: typeof loginUserStore.loginUser.id,
        isOwner: isOwner.value
      })
  
  // 等待响应式数据更新完成
  await nextTick()
  await new Promise(resolve => setTimeout(resolve, 500))
  
  // 再次检查权限
  const appUserId = getAppOwnerId()
  const loginUserId = loginUserStore.loginUser.id
  
  console.log('权限检查详情:', {
    appUserId,
    loginUserId,
    appUserIdType: typeof appUserId,
    loginUserIdType: typeof loginUserId,
    appUserIdStr: appUserId != null ? String(appUserId) : null,
    loginUserIdStr: loginUserId != null ? String(loginUserId) : null,
    isMatch: appUserId != null && loginUserId != null && String(appUserId) === String(loginUserId),
    isOwnerComputed: isOwner.value
  })
  
  // 如果ID匹配但isOwner还是false，可能是响应式更新问题
  if (appUserId != null && loginUserId != null) {
    const isMatch = String(appUserId) === String(loginUserId)
    if (isMatch && !isOwner.value) {
      console.warn('⚠️ ID匹配但isOwner为false，可能是响应式更新问题')
      console.warn('强制刷新登录用户信息...')
      await loginUserStore.fetchLoginUser()
      await nextTick()
      await new Promise(resolve => setTimeout(resolve, 300))
      console.log('刷新后isOwner:', isOwner.value)
    } else if (!isMatch) {
      console.error('❌ ID不匹配！', {
        appUserId,
        loginUserId,
        appUserIdStr: String(appUserId),
        loginUserIdStr: String(loginUserId)
      })
    }
  } else {
    console.warn('⚠️ 缺少必要的ID信息:', {
      appUserId,
      loginUserId
    })
  }
  
  console.log('=== 最终状态 ===', {
    appUserId: getAppOwnerId(),
    loginUserId: loginUserStore.loginUser.id,
    isOwner: isOwner.value
  })
  
  // 确保 appInfo 加载完成后再加载历史，以便自动生成功能可以访问 initPrompt
  await loadHistory()
  
  console.log('=== onMounted 完成 ===')
})
</script>

<style scoped>
.app-chat-page {
  max-width: 1400px;
  margin: 0 auto;
}

.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.app-name {
  margin: 0;
  font-size: 24px;
  color: #1890ff;
}

.code-gen-type-tag {
  margin: 0;
}

.header-right {
  display: flex;
  gap: 12px;
}

.main-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: calc(100vh - 200px);
}

.status-section {
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  background: #fff;
  overflow: hidden;
}

.status-header {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  background: #fafafa;
}

.status-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 500;
}

.status-content {
  padding: 16px;
}

.status-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #1890ff;
}

.agent-status-section {
  margin: 0;
}

.preview-section {
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.preview-header h3 {
  margin: 0;
}

.preview-actions {
  display: flex;
  gap: 8px;
}

.preview-content {
  flex: 1;
  position: relative;
}

.preview-iframe {
  width: 100%;
  height: 100%;
  border: none;
}

.preview-generating {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 16px;
  color: #1890ff;
  background-color: #fff;
}

.preview-placeholder {
  width: 100%;
  height: 100%;
  background: #f6f8fb;
  border-radius: 0 0 8px 8px;
  overflow: hidden;
}

.preview-placeholder-iframe {
  width: 100%;
  height: 100%;
  border: none;
}

.preview-iframe-wrapper {
  width: 100%;
  height: 100%;
  position: relative;
}
</style>

