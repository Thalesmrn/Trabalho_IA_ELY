// Detectar a porta automaticamente baseada na URL atual
function getApiUrl() {
    // Se estiver rodando no navegador, usa a mesma porta
    if (window.location.port) {
        const url = `${window.location.protocol}//${window.location.hostname}:${window.location.port}`;
        console.log('URL detectada do navegador:', url);
        return url;
    }
    // Fallback para porta padrão
    const defaultUrl = 'http://localhost:8000';
    console.log('Usando URL padrão:', defaultUrl);
    return defaultUrl;
}

const API_URL = getApiUrl();
console.log('API URL configurada:', API_URL);

let conversationHistory = [];

// Elementos do DOM
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const dbInfo = document.getElementById('dbInfo');

// Testar conexão ao carregar
async function testConnection() {
    try {
        const response = await fetch(`${API_URL}/test`);
        const data = await response.json();
        console.log('Teste de conexão:', data);
    } catch (error) {
        console.error('Erro no teste de conexão:', error);
    }
}

// Carregar informações da base de dados ao iniciar
testConnection();
loadDatabaseInfo();

// Event listeners
sendButton.addEventListener('click', sendMessage);
messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

async function loadDatabaseInfo() {
    try {
        const response = await fetch(`${API_URL}/health`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.status === 'healthy') {
            dbInfo.innerHTML = `
                <p><strong>Status:</strong> <span style="color: green;">✓ Conectado</span></p>
                <p><strong>Total de registros:</strong> ${data.rows.toLocaleString('pt-BR')}</p>
                <p><strong>Colunas disponíveis:</strong> ${data.columns.length}</p>
                <div class="columns-list">
                    ${data.columns.map(col => `<span class="column-badge">${col}</span>`).join('')}
                </div>
            `;
        } else {
            dbInfo.innerHTML = `
                <p style="color: orange;"><strong>Status:</strong> ⚠️ Servidor conectado mas dados não carregados</p>
                <p>Verifique se o arquivo CSV está no local correto.</p>
            `;
        }
    } catch (error) {
        dbInfo.innerHTML = `
            <p style="color: red;"><strong>Erro de conexão:</strong> Não foi possível conectar ao servidor</p>
            <p style="font-size: 0.9em;">Certifique-se de que o servidor está rodando em ${API_URL}</p>
            <p style="font-size: 0.9em;">Erro: ${error.message}</p>
        `;
        console.error('Erro ao carregar informações:', error);
    }
}

let isProcessing = false;

async function sendMessage() {
    const message = messageInput.value.trim();
    
    if (!message) return;
    
    // Prevenir múltiplas requisições simultâneas
    if (isProcessing) {
        console.log('Já há uma requisição em processamento, ignorando...');
        return;
    }
    
    isProcessing = true;
    
    // Adicionar mensagem do usuário ao chat
    addMessageToChat(message, 'user');
    messageInput.value = '';
    sendButton.disabled = true;
    
    // Mostrar indicador de carregamento
    const loadingId = addMessageToChat('Processando sua pergunta...', 'bot', true);
    
    try {
        console.log('Enviando mensagem para:', `${API_URL}/chat`);
        console.log('Mensagem:', message);
        
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                conversation_id: null
            })
        });
        
        console.log('Resposta recebida:', response.status, response.statusText);
        
        if (!response.ok) {
            // Ler o texto primeiro
            const responseText = await response.text();
            let errorText = `Erro HTTP: ${response.status} ${response.statusText}`;
            
            // Tentar fazer parse como JSON
            try {
                const errorData = JSON.parse(responseText);
                errorText = errorData.detail || errorData.message || errorText;
            } catch (e) {
                // Se não for JSON, usar o texto diretamente
                errorText = responseText || errorText;
            }
            
            throw new Error(errorText);
        }
        
        const data = await response.json();
        console.log('Dados recebidos:', data);
        
        // Remover mensagem de carregamento
        removeMessage(loadingId);
        
        // Adicionar resposta do bot
        addMessageToChat(data.response, 'bot', false, data.data);
        
    } catch (error) {
        removeMessage(loadingId);
        let errorMessage = 'Desculpe, ocorreu um erro ao processar sua pergunta.';
        
        console.error('Erro completo:', error);
        console.error('Tipo do erro:', error.name);
        console.error('Mensagem do erro:', error.message);
        
        // Verificar diferentes tipos de erros de conexão
        const isConnectionError = 
            error.message.includes('Failed to fetch') || 
            error.message.includes('NetworkError') || 
            error.message.includes('ERR_CONNECTION_REFUSED') ||
            error.message.includes('ERR_CONNECTION_RESET') ||
            error.message.includes('ERR_NETWORK_CHANGED') ||
            error.name === 'TypeError' ||
            error.message.includes('fetch');
        
        if (isConnectionError) {
            errorMessage = `❌ Erro de conexão: Não foi possível conectar ao servidor.\n\n` +
                          `URL tentada: ${API_URL}/chat\n\n` +
                          `Verifique:\n` +
                          `1. Se o servidor está rodando (veja o terminal do VS Code)\n` +
                          `2. Se a porta está correta (o servidor mostra qual porta usar)\n` +
                          `3. Se você está acessando pelo navegador em http://localhost:[PORTA]\n` +
                          `4. Se não há firewall bloqueando\n\n` +
                          `💡 Dica: O servidor deve mostrar uma mensagem como:\n` +
                          `"📊 Acesse o frontend em: http://localhost:8000"\n` +
                          `Use exatamente essa URL no navegador!`;
        } else {
            errorMessage = `❌ Erro: ${error.message}`;
        }
        
        addMessageToChat(errorMessage, 'bot');
    } finally {
        isProcessing = false;
        sendButton.disabled = false;
        messageInput.focus();
    }
}

function addMessageToChat(message, sender, isLoading = false, data = null) {
    const messageDiv = document.createElement('div');
    const messageId = `msg-${Date.now()}-${Math.random()}`;
    messageDiv.id = messageId;
    messageDiv.className = `message ${sender}-message`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (isLoading) {
        contentDiv.innerHTML = `<span class="loading"></span> ${message}`;
    } else {
        // Converter quebras de linha em <br>
        const formattedMessage = message.replace(/\n/g, '<br>');
        contentDiv.innerHTML = formattedMessage;
        
        // Se houver dados, adicionar tabela
        if (data && Array.isArray(data) && data.length > 0) {
            const table = createDataTable(data);
            contentDiv.appendChild(table);
        }
    }
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    
    // Scroll para o final
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return messageId;
}

function removeMessage(messageId) {
    const message = document.getElementById(messageId);
    if (message) {
        message.remove();
    }
}

function createDataTable(data) {
    const tableContainer = document.createElement('div');
    tableContainer.className = 'data-table';
    
    const table = document.createElement('table');
    
    // Cabeçalho
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    
    if (data.length > 0) {
        Object.keys(data[0]).forEach(key => {
            const th = document.createElement('th');
            th.textContent = key;
            headerRow.appendChild(th);
        });
    }
    
    thead.appendChild(headerRow);
    table.appendChild(thead);
    
    // Corpo
    const tbody = document.createElement('tbody');
    data.forEach(row => {
        const tr = document.createElement('tr');
        Object.values(row).forEach(value => {
            const td = document.createElement('td');
            td.textContent = value !== null && value !== undefined ? String(value) : '';
            tr.appendChild(td);
        });
        tbody.appendChild(tr);
    });
    
    table.appendChild(tbody);
    tableContainer.appendChild(table);
    
    return tableContainer;
}

// Verificar conexão periodicamente
setInterval(loadDatabaseInfo, 30000); // A cada 30 segundos

