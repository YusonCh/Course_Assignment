import { defineStore } from 'pinia'
import { ref } from 'vue'
// 已移除用户系统，不再需要获取登录用户信息

export const useLoginUserStore = defineStore('loginUser', () => {
  // 由于已移除用户系统，所有人都是"已登录"状态
  const loginUser = ref<API.LoginUserVO>({
    userName: 'Guest',
  })

  async function fetchLoginUser() {
    // 不再调用后端API，直接设置为默认用户
    loginUser.value = {
      userName: 'Guest',
    }
  }

  function setLoginUser(newLoginUser: any) {
    loginUser.value = newLoginUser
  }

  return { loginUser, fetchLoginUser, setLoginUser }
})

