// static/js/app.js
const { createApp, ref, reactive, onMounted, onUnmounted } = Vue;

createApp({
  setup() {
    const currentView = ref('upload');
    const isDragging = ref(false);
    const currentTask = ref(null);
    const tasks = ref([]);
    const settings = reactive({
      whisper_model: 'tiny',
      language_preference: 'chinese_only',
      baidu_app_id: '',
      baidu_secret_key: '',
    });
    const settingsSaved = ref(false);
    const allowedFormats = '.mp4,.avi,.mkv,.mov,.webm';
    let pollTimer = null;

    const stageLabels = {
      extracting_audio: '提取音频中...',
      speech_recognition: '识别语音中...',
      translating: '翻译文字中...',
      generating_markdown: '生成文档中...',
      done: '处理完成',
      '': '准备中...',
    };

    const statusLabels = {
      pending: '等待中',
      processing: '处理中',
      completed: '已完成',
      failed: '失败',
    };

    function stageLabel(stage) {
      return stageLabels[stage] || stage;
    }

    function statusLabel(status) {
      return statusLabels[status] || status;
    }

    function formatTime(ts) {
      if (!ts) return '-';
      return new Date(ts).toLocaleString('zh-CN');
    }

    async function handleFileSelect(e) {
      const file = e.target.files[0];
      if (file) await uploadFile(file);
    }

    async function handleDrop(e) {
      isDragging.value = false;
      const file = e.dataTransfer.files[0];
      if (file) await uploadFile(file);
    }

    async function uploadFile(file) {
      const formData = new FormData();
      formData.append('file', file);

      try {
        const resp = await fetch('/upload', { method: 'POST', body: formData });
        const data = await resp.json();
        if (resp.ok) {
          currentTask.value = { id: data.task_id, filename: data.filename, progress: 0, stage: '', status: 'processing' };
          startPolling(data.task_id);
        } else {
          alert(data.error || '上传失败');
        }
      } catch (err) {
        alert('上传出错: ' + err.message);
      }
    }

    function startPolling(taskId) {
      stopPolling();
      pollTimer = setInterval(async () => {
        try {
          const resp = await fetch(`/progress/${taskId}`);
          if (!resp.ok) { stopPolling(); return; }
          const data = await resp.json();
          currentTask.value = { ...currentTask.value, ...data };
          if (data.status === 'completed' || data.status === 'failed') {
            stopPolling();
          }
        } catch {
          stopPolling();
        }
      }, 2000);
    }

    function stopPolling() {
      if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    }

    function cancelTask() {
      stopPolling();
      currentTask.value = null;
    }

    async function loadHistory() {
      try {
        const resp = await fetch('/history');
        tasks.value = await resp.json();
      } catch (err) {
        console.error('加载历史失败:', err);
      }
    }

    async function downloadResult(task) {
      window.open(`/download/${task.id}`, '_blank');
    }

    function viewResult(task) {
      window.open(`/download/${task.id}`, '_blank');
    }

    async function deleteTask(taskId) {
      if (!confirm('确定删除此记录？')) return;
      try {
        await fetch(`/delete/${taskId}`, { method: 'DELETE' });
        tasks.value = tasks.value.filter(t => t.id !== taskId);
      } catch (err) {
        alert('删除失败: ' + err.message);
      }
    }

    async function loadSettings() {
      try {
        const resp = await fetch('/settings');
        const data = await resp.json();
        Object.assign(settings, data);
      } catch (err) {
        console.error('加载设置失败:', err);
      }
    }

    async function saveSettings() {
      try {
        const resp = await fetch('/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(settings),
        });
        if (resp.ok) {
          settingsSaved.value = true;
          setTimeout(() => { settingsSaved.value = false; }, 2000);
        }
      } catch (err) {
        alert('保存失败: ' + err.message);
      }
    }

    onUnmounted(() => { stopPolling(); });

    return {
      currentView, isDragging, currentTask, tasks, settings,
      settingsSaved, allowedFormats,
      stageLabel, statusLabel, formatTime,
      handleFileSelect, handleDrop, cancelTask,
      loadHistory, downloadResult, viewResult, deleteTask,
      loadSettings, saveSettings,
    };
  },
}).mount('body');
