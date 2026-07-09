// 拖拽上传 + 文件列表管理
document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileList = document.getElementById('file-list');
    const pasteText = document.getElementById('paste-text');
    const uploadForm = document.getElementById('upload-form');

    let selectedFiles = [];

    // 点击区域弹出文件选择
    dropZone.addEventListener('click', () => fileInput.click());

    // 拖拽事件
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove('dragover');
        addFiles(e.dataTransfer.files);
    });

    // 文件选择
    fileInput.addEventListener('change', () => {
        addFiles(fileInput.files);
    });

    function addFiles(files) {
        for (const f of files) {
            if (selectedFiles.find(sf => sf.name === f.name && sf.size === f.size)) continue;
            selectedFiles.push(f);
        }
        renderFileList();
    }

    function renderFileList() {
        fileList.innerHTML = '';
        selectedFiles.forEach((f, idx) => {
            const li = document.createElement('li');
            li.innerHTML = `
                <span>📄 ${f.name}</span>
                <span class="text-muted text-sm">${formatSize(f.size)}</span>
                <button type="button" class="remove-file" data-idx="${idx}">&times;</button>
            `;
            fileList.appendChild(li);
        });

        // 绑定删除按钮
        fileList.querySelectorAll('.remove-file').forEach(btn => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.dataset.idx);
                selectedFiles.splice(idx, 1);
                renderFileList();
                // 重置 file input
                const dt = new DataTransfer();
                selectedFiles.forEach(f => dt.items.add(f));
                fileInput.files = dt.files;
            });
        });
    }

    function formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }

    // 提交：如果有文件则上传文件，否则提交粘贴文本
    uploadForm.addEventListener('submit', (e) => {
        const hasFiles = selectedFiles.length > 0;
        const hasPaste = pasteText.value.trim().length > 0;

        if (!hasFiles && !hasPaste) {
            e.preventDefault();
            alert('请上传文件或粘贴扫描文本');
            return;
        }

        // 如果有文件，清空粘贴框（避免重复）
        if (hasFiles) {
            pasteText.value = '';
        }

        // 同时把文件添加到 FormData
        if (hasFiles) {
            e.preventDefault();
            const formData = new FormData();
            selectedFiles.forEach(f => formData.append('files', f));
            if (pasteText.value.trim()) {
                formData.append('paste_text', pasteText.value.trim());
            }

            const submitBtn = document.getElementById('submit-btn');
            submitBtn.disabled = true;
            submitBtn.textContent = '解析中...';

            fetch(uploadForm.action, {
                method: 'POST',
                body: formData,
            }).then(resp => {
                if (resp.redirected) {
                    window.location.href = resp.url;
                } else {
                    return resp.text().then(html => {
                        document.documentElement.innerHTML = html;
                    });
                }
            }).catch(err => {
                alert('上传失败: ' + err.message);
                submitBtn.disabled = false;
                submitBtn.textContent = '🔍 解析并保存';
            });
        }
    });
});
