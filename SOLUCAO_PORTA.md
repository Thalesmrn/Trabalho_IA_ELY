# 🔧 Solução: Porta 8000 já está em uso

## Solução Rápida

### Opção 1: Fechar o processo anterior (RECOMENDADO)

1. **Encontre o terminal onde o servidor está rodando**
   - Procure por uma janela de terminal com o servidor rodando
   - Feche essa janela ou pressione `Ctrl+C` nela

2. **Ou encontre o processo manualmente:**
   ```bash
   netstat -ano | findstr :8000
   ```
   Isso mostrará o PID (número do processo)

3. **Encerre o processo:**
   ```bash
   taskkill /PID [NUMERO_DO_PID] /F
   ```
   Substitua `[NUMERO_DO_PID]` pelo número que apareceu no comando anterior

### Opção 2: Usar porta alternativa (AUTOMÁTICO)

O servidor agora detecta automaticamente se a porta 8000 está em uso e tenta usar portas alternativas (8001, 8002, 8003, 8080, 3000).

**Importante:** Se usar porta alternativa, o frontend detectará automaticamente a porta correta baseado na URL do navegador.

### Opção 3: Aguardar alguns segundos

Às vezes o sistema leva alguns segundos para liberar a porta. Aguarde 10-15 segundos e tente novamente.

## Como verificar se funcionou

1. Execute o servidor:
   ```bash
   cd backend
   python main.py
   ```

2. Você verá uma mensagem indicando qual porta está sendo usada:
   ```
   📊 Acesse o frontend em: http://localhost:8000
   ```
   (ou outra porta se a 8000 estiver ocupada)

3. Acesse a URL mostrada no navegador

## Dica

Se você tiver múltiplas instâncias do VS Code ou terminais abertos, certifique-se de fechar todos os servidores anteriores antes de iniciar um novo.


