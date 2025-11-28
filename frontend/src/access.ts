import router from './router'

router.beforeEach(async (to, from, next) => {
  // 简化路由守卫，不做任何检查
  next()
})

