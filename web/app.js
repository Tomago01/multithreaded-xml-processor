// DOM elements
const xmlFilesInput = document.getElementById('xmlFiles');
const dropArea = document.getElementById('dropArea');
const uploadLabel = document.getElementById('uploadLabel');
const fileList = document.getElementById('fileList');
const uploadBtn = document.getElementById('uploadBtn');
const selectAllBtn = document.getElementById('selectAllBtn');
const downloadAllBtn = document.getElementById('downloadAllBtn');
const status = document.getElementById('status');
const statusIcon = status.querySelector('.status-icon');
const statusText = status.querySelector('.status-text');
const resultsList = document.getElementById('resultsList');

// State
let selectedFiles = [];
let allJsonFiles = [];
let selectAll = false;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  console.log('Stránka načtena');
  loadResults();
});

// Drag & drop
dropArea.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropArea.classList.add('dragover');
  console.log('Drag over');
});

dropArea.addEventListener('dragleave', () => {
  dropArea.classList.remove('dragover');
  console.log('Drag leave');
});

dropArea.addEventListener('drop', (e) => {
  e.preventDefault();
  e.stopPropagation();
  dropArea.classList.remove('dragover');
  console.log('Drop event');
  
  const files = Array.from(e.dataTransfer.files).filter(f => 
    f.name.toLowerCase().endsWith('.xml')
  );
  
  console.log('Dropped files:', files.length);
  
  if (files.length > 0) {
    addFiles(files);
  } else {
    showToast('Pouze .xml soubory jsou povoleny', 'error');
  }
});

// Kliknutí na upload label
uploadLabel.addEventListener('click', (e) => {
  console.log('Upload label clicked');
  e.preventDefault();
  e.stopPropagation();
  xmlFilesInput.click();
});

// File input change
xmlFilesInput.addEventListener('change', (e) => {
  console.log('File input changed');
  const files = Array.from(e.target.files);
  const xmlFiles = files.filter(f => f.name.toLowerCase().endsWith('.xml'));
  
  console.log('Selected files:', xmlFiles.length);
  
  if (xmlFiles.length === 0 && files.length > 0) {
    showToast('Pouze .xml soubory jsou povoleny', 'error');
    return;
  }
  
  addFiles(xmlFiles);
  xmlFilesInput.value = '';
});

// Přidat soubory
function addFiles(files) {
  console.log('Adding files:', files.length);
  
  const existingNames = selectedFiles.map(f => f.name);
  const newFiles = files.filter(file => !existingNames.includes(file.name));
  
  if (newFiles.length === 0 && files.length > 0) {
    showToast('Některé soubory jsou již v seznamu', 'warning');
    return;
  }
  
  selectedFiles = [...selectedFiles, ...newFiles];
  console.log('Total selected files:', selectedFiles.length);
  
  updateFileList();
  
  // Povolit tlačítko
  uploadBtn.disabled = selectedFiles.length === 0;
  console.log('Upload button disabled:', uploadBtn.disabled);
  
  if (selectedFiles.length > 0) {
    updateStatus('📁', `Vybráno ${selectedFiles.length} soubor${selectedFiles.length === 1 ? '' : 'ů'}`);
  }
  
  if (newFiles.length > 0) {
    showToast(`Přidáno ${newFiles.length} soubor${newFiles.length === 1 ? '' : 'ů'}`);
  }
}

// Odebrat soubor
function removeFile(index) {
  console.log('Removing file at index:', index);
  selectedFiles.splice(index, 1);
  updateFileList();
  
  uploadBtn.disabled = selectedFiles.length === 0;
  console.log('Upload button disabled after removal:', uploadBtn.disabled);
  
  if (selectedFiles.length > 0) {
    updateStatus('📁', `Vybráno ${selectedFiles.length} soubor${selectedFiles.length === 1 ? '' : 'ů'}`);
  } else {
    updateStatus('📂', 'Připraveno k nahrání');
  }
}

// Odebrat všechny soubory
function removeAllFiles() {
  if (selectedFiles.length === 0) return;
  
  console.log('Removing all files');
  selectedFiles = [];
  updateFileList();
  uploadBtn.disabled = true;
  updateStatus('📂', 'Připraveno k nahrání');
  showToast('Všechny soubory odebrány');
}

// Update file list
function updateFileList() {
  console.log('Updating file list, files:', selectedFiles.length);
  fileList.innerHTML = '';
  
  if (selectedFiles.length === 0) {
    const emptyDiv = document.createElement('div');
    emptyDiv.className = 'empty-upload-state';
    emptyDiv.innerHTML = `<p>Žádné soubory nebyly vybrány</p>`;
    fileList.appendChild(emptyDiv);
    return;
  }
  
  const header = document.createElement('div');
  header.className = 'file-list-header';
  header.innerHTML = `
    <span>Vybráno ${selectedFiles.length} soubor${selectedFiles.length === 1 ? '' : 'ů'}</span>
    <button type="button" class="remove-all-btn" title="Odebrat všechny">
      ❌ Odebrat vše
    </button>
  `;
  fileList.appendChild(header);
  
  // Přidat event listener pro "Odebrat vše"
  const removeAllBtn = header.querySelector('.remove-all-btn');
  removeAllBtn.addEventListener('click', function(e) {
    e.preventDefault();
    e.stopPropagation();
    removeAllFiles();
  });
  
  // Seznam souborů
  selectedFiles.forEach((file, index) => {
    const div = document.createElement('div');
    div.className = 'file-item';
    div.innerHTML = `
      <span class="file-icon">📄</span>
      <span class="file-name" title="${file.name}">${file.name}</span>
      <span class="file-size">(${formatSize(file.size)})</span>
      <button type="button" class="remove-btn" title="Odebrat" data-index="${index}">
        ×
      </button>
    `;
    fileList.appendChild(div);
  });
  
  // Přidat event listeners pro tlačítka odstranění
  document.querySelectorAll('.remove-btn').forEach(btn => {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      const index = parseInt(this.dataset.index);
      removeFile(index);
    });
  });
}

// Upload button - DŮLEŽITÉ: změna na async funkci
uploadBtn.addEventListener('click', async function(e) {
  e.preventDefault();
  e.stopPropagation();
  
  console.log('Upload button clicked');
  
  if (selectedFiles.length === 0) {
    console.log('No files to upload');
    showToast('Nejdříve vyberte soubory', 'error');
    return;
  }
  
  console.log('Starting upload of', selectedFiles.length, 'files');
  
  updateStatus('⏳', 'Nahrávám...');
  uploadBtn.disabled = true;
  uploadBtn.textContent = 'Nahrávám...';
  
  const formData = new FormData();
  selectedFiles.forEach(file => {
    formData.append('files', file);
  });
  
  try {
    console.log('Sending request to /upload-xml');
    
    const response = await fetch('/upload-xml', {
      method: 'POST',
      body: formData
    });
    
    console.log('Response status:', response.status);
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `Chyba ${response.status}`);
    }
    
    const data = await response.json();
    console.log('Upload successful:', data);
    
    updateStatus('✅', `Nahráno ${data.count} soubor${data.count === 1 ? '' : 'ů'}`);
    showToast(`✅ ${data.count} soubor${data.count === 1 ? '' : 'ů'} nahráno`);
    
    // Reset UI
    selectedFiles = [];
    updateFileList();
    uploadBtn.textContent = 'Nahrát soubory';
    
    // Načíst nové výsledky
    await loadResults();
    
  } catch (error) {
    console.error('Upload error:', error);
    updateStatus('❌', `Chyba: ${error.message}`);
    uploadBtn.disabled = false;
    uploadBtn.textContent = 'Nahrát soubory';
    showToast(`❌ ${error.message}`, 'error');
  }
});

// Select all button
selectAllBtn.addEventListener('click', function(e) {
  e.preventDefault();
  e.stopPropagation();
  
  selectAll = !selectAll;
  
  const checkboxes = document.querySelectorAll('.result-checkbox');
  checkboxes.forEach(checkbox => {
    checkbox.checked = selectAll;
  });
  
  selectAllBtn.textContent = selectAll ? 'Zrušit výběr' : 'Vybrat vše';
});

// Download all button
downloadAllBtn.addEventListener('click', async function(e) {
  e.preventDefault();
  e.stopPropagation();
  
  console.log('Download all clicked');
  
  try {
    updateStatus('⏳', 'Připravuji ZIP...');
    downloadAllBtn.disabled = true;
    downloadAllBtn.textContent = 'Připravuji...';
    
    const response = await fetch('/download-all');
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || 'Chyba při stahování');
    }
    
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'json_files.zip';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
    
    updateStatus('✅', 'ZIP stažen');
    showToast(`✅ Staženy všechny soubory jako ZIP`);
    
  } catch (error) {
    console.error('Download error:', error);
    updateStatus('❌', 'Chyba při stahování');
    showToast(`❌ ${error.message}`, 'error');
  } finally {
    downloadAllBtn.disabled = false;
    downloadAllBtn.textContent = 'Stáhnout vše (ZIP)';
  }
});

// Load results
async function loadResults() {
  console.log('Loading results...');
  
  try {
    const response = await fetch('/files');
    
    if (!response.ok) {
      throw new Error('Nelze načíst soubory');
    }
    
    const data = await response.json();
    console.log('Loaded results:', data.files.length, 'files');
    
    allJsonFiles = data.files;
    displayResults(data.files);
    
    // Update buttons
    downloadAllBtn.disabled = data.files.length === 0;
    selectAllBtn.disabled = data.files.length === 0;
    
    console.log('Download button disabled:', downloadAllBtn.disabled);
    
  } catch (error) {
    console.error('Error loading results:', error);
    displayResults([]);
    downloadAllBtn.disabled = true;
    selectAllBtn.disabled = true;
  }
}

// Display results
function displayResults(files) {
  console.log('Displaying results:', files.length);
  
  if (!files || files.length === 0) {
    resultsList.innerHTML = `
      <div class="empty-state">
        <p>Zatím žádné zpracované soubory.</p>
        <p>Začněte nahráním XML souborů.</p>
      </div>
    `;
    return;
  }
  
  resultsList.innerHTML = '';
  
  files.forEach((file, index) => {
    const div = document.createElement('div');
    div.className = `result-item ${index === files.length - 1 ? 'new' : ''}`;
    
    const displayName = file.length > 40 ? 
      file.substring(0, 37) + '...' : file;
    
    div.innerHTML = `
      <span class="file-icon">📄</span>
      <span class="result-name" title="${file}">${displayName}</span>
      <div class="result-actions">
        <a href="/files/${encodeURIComponent(file)}" class="download-link" download>
          Stáhnout
        </a>
      </div>
    `;
    
    resultsList.appendChild(div);
  });
}

// Update status
function updateStatus(icon, text) {
  statusIcon.textContent = icon;
  statusText.textContent = text;
  console.log('Status updated:', icon, text);
}

// Format file size
function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

// Show toast
function showToast(message, type = 'success') {
  console.log('Showing toast:', message, type);
  
  // Remove existing toast
  const existingToast = document.querySelector('.toast');
  if (existingToast) {
    existingToast.remove();
  }
  
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = message;
  
  if (type === 'error') {
    toast.style.background = '#e74c3c';
  } else if (type === 'warning') {
    toast.style.background = '#f39c12';
  } else {
    toast.style.background = '#27ae60';
  }
  
  document.body.appendChild(toast);
  
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => {
      if (toast.parentNode) {
        document.body.removeChild(toast);
      }
    }, 300);
  }, 3000);
}

// Auto-refresh results
setInterval(loadResults, 30000);