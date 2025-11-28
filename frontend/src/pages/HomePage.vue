<template>
  <div class="home-page">
    <div class="hero-section">
      <h1 class="hero-title">Zero-Code Multi-File Website Generator</h1>
      <p class="hero-desc">Generate complete multi-file website projects through AI conversation</p>
      <div class="create-section">
        <a-textarea
          v-model:value="userPrompt"
          :placeholder="defaultPlaceholder"
          :rows="8"
          :maxlength="2000"
          class="prompt-input"
          autocomplete="off"
          data-lpignore="true"
          data-form-type="other"
          data-ms-editor="false"
        />
        
        <a-button type="primary" size="large" @click="createApp" :loading="creating" class="create-btn">
          Generate Multi-File Website
        </a-button>
      </div>
    </div>
    
    <!-- Projects list area -->
    <div class="projects-section">
      <div class="section-header">
        <h2 class="section-title">Generated Projects</h2>
        <a-button type="text" @click="loadProjects" :loading="loading">
          <template #icon>
            <ReloadOutlined />
          </template>
          Refresh
        </a-button>
      </div>
      
      <a-spin :spinning="loading">
        <template v-if="!loading">
          <div v-if="projects.length === 0" class="empty-state">
            <a-empty description="No projects generated yet. Create one now!" />
          </div>
          <template v-else>
            <div class="projects-grid">
              <AppCard
                v-for="project in projects"
                :key="project.id"
                :app="project"
                @click="handleProjectClick(project)"
              />
            </div>
            
            <!-- 分页 -->
            <div v-if="total > 0" class="pagination-container">
              <a-pagination
                v-model:current="currentPage"
                v-model:pageSize="pageSize"
                :total="total"
                :show-size-changer="true"
                :page-size-options="['12', '24', '48']"
                show-total
                @change="handlePageChange"
                @showSizeChange="handlePageChange"
              />
            </div>
          </template>
        </template>
      </a-spin>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { addApp, listMyAppVoByPage } from '@/api/appController'
import AppCard from '@/components/AppCard.vue'

const router = useRouter()

// 项目列表相关状态
const projects = ref<API.AppVO[]>([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(12)
const total = ref(0)

const defaultPlaceholder = `Generate an "arXiv CS Daily" website, a daily aggregation and browsing platform focused on computer science papers.

Core Requirements:
1. Navigation system with the first item titled "Daily Update", followed by items covering major arXiv computer science fields including: Artificial Intelligence, Computer Vision, Machine Learning, Natural Language Processing, Theoretical Computer Science, Systems Architecture, and all other computer-related fields.
2. Clicking navigation items should filter and display papers in that field.
3. Home page displays papers in list format, showing the latest daily updated papers.
4. Each paper module includes: clickable title (links to detail page), submission time, field tags, author information (display first two authors' names).
5. Paper detail page should display complete paper information including: PDF link (support online viewing or download), full title, all authors and affiliations, submission date and update date, abstract, field categories.
6. Paper detail page should provide citation generation tools with BibTeX, APA, and IEEE formats, supporting one-click copy.
7. Use pure HTML, CSS, JavaScript only, no external framework dependencies.
8. Read paper information from JSON data file, which is the format returned by arXiv API.

Please generate a complete multi-file website according to my requirements, including index.html, style.css, script.js, and papers.json data file.`


const userPrompt = ref(defaultPlaceholder)
const creating = ref(false)
const codeGenType = ref('multi_file') // 固定为多文件网页

const createApp = async () => {
  if (!userPrompt.value.trim()) {
    message.warning('Please enter application description')
    return
  }

  creating.value = true
  try {
    const requestData = {
      initPrompt: userPrompt.value.trim(),
      codeGenType: codeGenType.value,
      app_name: userPrompt.value.trim().slice(0, 50) || '新网站', // 自动生成应用名称
    }
    console.log('发送创建应用请求:', requestData)
    
    const res = await addApp(requestData)
    console.log('创建应用响应:', res)

    if (res.data.code === 0 && res.data.data) {
      message.success('Application created successfully, starting website generation...')
      const appId = String(res.data.data)
      console.log('应用创建成功，ID:', appId)
      
      // 刷新项目列表
      await loadProjects()
      
      // 直接跳转到生成页面
      try {
        await router.push(`/app/chat/${appId}`)
        console.log('成功跳转到应用对话页面')
      } catch (routerError: any) {
        console.error('路由跳转失败:', routerError)
        message.error('Navigation failed, please access the app manually')
        // 如果路由跳转失败，尝试使用 window.location
        window.location.href = `/app/chat/${appId}`
      }
    } else {
      const errorMsg = res.data?.message || 'Creation failed, please try again'
      console.error('创建应用失败，响应数据:', res.data)
      message.error('创建失败：' + errorMsg)
    }
  } catch (error: any) {
    console.error('创建应用异常:', error)
    
    let errorMsg = 'Creation failed, please try again'
    if (error?.response?.data?.message) {
      errorMsg = error.response.data.message
    } else if (error?.message) {
      errorMsg = error.message
    }
    
    message.error(errorMsg)
  } finally {
    creating.value = false
  }
}

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    console.log('开始加载项目列表，参数:', {
      current: currentPage.value,
      pageSize: pageSize.value
    })
    
    const res = await listMyAppVoByPage({
      pageNum: currentPage.value,
      pageSize: pageSize.value,
    })
    
    console.log('项目列表API响应:', res)
    
    if (res.data && res.data.code === 0 && res.data.data) {
      const data = res.data.data
      projects.value = data.records || []
      total.value = data.total || 0
      console.log('成功加载项目列表:', {
        count: projects.value.length,
        total: total.value
      })
    } else {
      console.error('API返回格式错误:', res.data)
      message.error(res.data?.message || '加载项目列表失败')
      projects.value = []
      total.value = 0
    }
  } catch (error: any) {
    console.error('加载项目列表异常:', error)
    console.error('错误详情:', error.response?.data || error.message)
    message.error(error.response?.data?.message || '加载项目列表失败，请检查网络连接')
    projects.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// 处理项目点击
const handleProjectClick = (project: API.AppVO) => {
  router.push(`/app/chat/${project.id}`)
}

// 处理分页变化
const handlePageChange = () => {
  loadProjects()
}

// 页面加载时获取项目列表
onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.home-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 40px 20px;
}

.hero-section {
  text-align: center;
  padding: 60px 0;
  margin-bottom: 60px;
}

.hero-title {
  font-size: 42px;
  font-weight: bold;
  color: #1890ff;
  margin-bottom: 20px;
}

.hero-desc {
  font-size: 18px;
  color: #666;
  margin-bottom: 48px;
}

.create-section {
  max-width: 700px;
  margin: 0 auto;
}

.prompt-input {
  margin-bottom: 24px;
}

.create-btn {
  width: 100%;
  height: 52px;
  font-size: 18px;
  font-weight: 500;
}

/* 项目列表区域 */
.projects-section {
  margin-top: 60px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.section-title {
  font-size: 24px;
  font-weight: bold;
  color: #333;
  margin: 0;
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 24px;
  margin-bottom: 32px;
}

.empty-state {
  padding: 60px 0;
  text-align: center;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 32px;
  padding: 20px 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .home-page {
    padding: 20px 16px;
  }
  
  .hero-title {
    font-size: 32px;
  }
  
  .hero-section {
    padding: 40px 0;
    margin-bottom: 40px;
  }
  
  .projects-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  
  .section-title {
    font-size: 20px;
  }
}
</style>

