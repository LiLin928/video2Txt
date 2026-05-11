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
      default_subtitle_type: 'soft',
      default_subtitle_style: 'simple',
      default_subtitle_distance: '10',
    });
    const settingsSaved = ref(false);
    const allowedFormats = '.mp4,.avi,.mkv,.mov,.webm';
    let pollTimer = null;

    // 字幕选项（上传时使用）
    const subtitleOptions = reactive({
      type: 'soft',
      style: 'simple',
      distance: '10',
    });

    const stageLabels = {
      extracting_audio: '提取音频中...',
      speech_recognition: '识别语音中...',
      translating: '翻译文字中...',
      generating_srt: '生成字幕中...',
      burning_subtitles: '烧录字幕中...',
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

    const subtitleTypeLabels = {
      soft: '软字幕',
      hard: '硬字幕',
    };

    function stageLabel(stage) {
      return stageLabels[stage] || stage;
    }

    function statusLabel(status) {
      return statusLabels[status] || status;
    }

    function subtitleTypeLabel(type) {
      return subtitleTypeLabels[type] || type || '软字幕';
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
      formData.append('subtitle_type', subtitleOptions.type);
      formData.append('subtitle_style', subtitleOptions.style);
      formData.append('subtitle_distance', subtitleOptions.distance);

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

    async function downloadSrt(task) {
      window.open(`/download/srt/${task.id}`, '_blank');
    }

    async function downloadVideo(task) {
      window.open(`/download/video/${task.id}`, '_blank');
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
        // 同步更新上传选项的默认值
        subtitleOptions.type = data.default_subtitle_type || 'soft';
        subtitleOptions.style = data.default_subtitle_style || 'simple';
        subtitleOptions.distance = data.default_subtitle_distance || '10';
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

    onMounted(() => {
      loadSettings();
    });

    onUnmounted(() => { stopPolling(); });

    return {
      currentView, isDragging, currentTask, tasks, settings,
      settingsSaved, allowedFormats, subtitleOptions,
      stageLabel, statusLabel, subtitleTypeLabel, formatTime,
      handleFileSelect, handleDrop, cancelTask,
      loadHistory, downloadResult, viewResult, downloadSrt, downloadVideo, deleteTask,
      loadSettings, saveSettings,
    };
  },
}).mount('body');