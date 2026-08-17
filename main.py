import pygame
import random
import numpy as np

# Inicialização do Pygame e áudio
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1)

# Configurações de tela e grade
LARGURA_GRADE, ALTURA_GRADE = 300, 600
ALTURA_PAINEL = 50
LARGURA_TELA, ALTURA_TELA = LARGURA_GRADE, ALTURA_GRADE + ALTURA_PAINEL

TAMANHO_BLOCO = 30
COLUNAS = LARGURA_GRADE // TAMANHO_BLOCO
LINHAS = ALTURA_GRADE // TAMANHO_BLOCO

TELA = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
pygame.display.set_caption("Tetris 2D")

FONTE = pygame.font.SysFont("Arial", 24, bold=True)

# Cores (RGB)
PRETO = (0, 0, 0)
CINZA = (40, 40, 40)
BRANCO = (255, 255, 255)
AMARELO_TEXTO = (255, 215, 0)

CORES_PEÇAS = [
    (0, 255, 255),  # Ciano (I)
    (255, 255, 0),  # Amarelo (O)
    (128, 0, 128),  # Roxo (T)
    (0, 255, 0),    # Verde (S)
    (255, 0, 0),    # Vermelho (Z)
    (0, 0, 255),    # Azul (J)
    (255, 127, 0)   # Laranja (L)
]

FORMATOS = [
    [[1, 1, 1, 1]],
    [[1, 1], [1, 1]],
    [[0, 1, 0], [1, 1, 1]],
    [[0, 1, 1], [1, 1, 0]],
    [[1, 1, 0], [0, 1, 1]],
    [[1, 0, 0], [1, 1, 1]],
    [[0, 0, 1], [1, 1, 1]]
]

# --- SINTETIZADOR DE ÁUDIO SIMPLES ---


def gerar_som(freq, duracao, volume=0.3):
    amostras = (np.sin(2 * np.pi * np.arange(44100 * duracao)
                * freq / 44100)).astype(np.float32)
    som_bytes = (amostras * volume * 32767).astype(np.int16)
    return pygame.mixer.Sound(buffer=som_bytes.tobytes())


# Efeitos sonoros gerados dinamicamente
SOM_ROTACAO = gerar_som(440, 0.05)   # Tom rápido
SOM_QUEDA = gerar_som(200, 0.08)     # Tom grave rápido
SOM_LINHA = gerar_som(880, 0.2)      # Tom agudo de vitória


class Peca:
    def __init__(self, x, y, formato):
        self.x = x
        self.y = y
        self.formato = formato
        self.cor = CORES_PEÇAS[FORMATOS.index(formato)]

    def rotacionar(self):
        self.formato = [list(linha) for linha in zip(*self.formato[::-1])]


def criar_grade(blocos_fixos={}):
    grade = [[PRETO for _ in range(COLUNAS)] for _ in range(LINHAS)]
    for (x, y), cor in blocos_fixos.items():
        grade[y][x] = cor
    return grade


def posicao_valida(peca, grade):
    posicoes_aceitas = [(x, y) for x in range(COLUNAS)
                        for y in range(LINHAS) if grade[y][x] == PRETO]
    for y_idx, linha in enumerate(peca.formato):
        for x_idx, bloco in enumerate(linha):
            if bloco:
                px = peca.x + x_idx
                py = peca.y + y_idx
                if py >= 0 and (px, py) not in posicoes_aceitas:
                    return False
    return True


def limpar_linhas(grade, blocos_fixos):
    linhas_completas = 0
    for y in range(LINHAS - 1, -1, -1):
        linha = grade[y]
        if PRETO not in linha:
            linhas_completas += 1
            for x in range(COLUNAS):
                del blocos_fixos[(x, y)]
            novos_blocos = {}
            for (bx, by), cor in blocos_fixos.items():
                if by < y:
                    novos_blocos[(bx, by + 1)] = cor
                else:
                    novos_blocos[(bx, by)] = cor
            blocos_fixos.clear()
            blocos_fixos.update(novos_blocos)
    return linhas_completas


def desenhar_tela(superficie, grade, pontuacao):
    superficie.fill(PRETO)

    # Desenhar painel superior de pontuação
    pygame.draw.rect(superficie, CINZA, (0, 0, LARGURA_TELA, ALTURA_PAINEL))
    texto_pontos = FONTE.render(f"Pontos: {pontuacao}", True, AMARELO_TEXTO)
    superficie.blit(texto_pontos, (15, 10))

    # Desenhar a grade de jogo abaixo do painel
    for y in range(LINHAS):
        for x in range(COLUNAS):
            pos_y = ALTURA_PAINEL + y * TAMANHO_BLOCO
            pos_x = x * TAMANHO_BLOCO
            pygame.draw.rect(
                superficie, grade[y][x], (pos_x, pos_y, TAMANHO_BLOCO, TAMANHO_BLOCO))
            pygame.draw.rect(superficie, CINZA, (pos_x, pos_y,
                             TAMANHO_BLOCO, TAMANHO_BLOCO), 1)


def main():
    blocos_fixos = {}
    grade = criar_grade(blocos_fixos)

    peca_atual = Peca(COLUNAS // 2 - 1, 0, random.choice(FORMATOS))
    relogio = pygame.time.Clock()
    tempo_queda = 0
    velocidade_queda = 0.5
    pontuacao = 0
    rodando = True

    # Tabela de pontuação (1 linha: 100, 2: 300, 3: 500, 4: 800)
    TABELA_PONTOS = {1: 100, 2: 300, 3: 500, 4: 800}

    while rodando:
        grade = criar_grade(blocos_fixos)
        dt = relogio.tick(60) / 1000
        tempo_queda += dt

        if tempo_queda >= velocidade_queda:
            tempo_queda = 0
            peca_atual.y += 1
            if not posicao_valida(peca_atual, grade):
                peca_atual.y -= 1
                SOM_QUEDA.play()

                for y_idx, linha in enumerate(peca_atual.formato):
                    for x_idx, bloco in enumerate(linha):
                        if bloco:
                            blocos_fixos[(peca_atual.x + x_idx,
                                          peca_atual.y + y_idx)] = peca_atual.cor

                linhas_limpas = limpar_linhas(grade, blocos_fixos)
                if linhas_limpas > 0:
                    SOM_LINHA.play()
                    pontuacao += TABELA_PONTOS.get(linhas_limpas, 1000)

                peca_atual = Peca(COLUNAS // 2 - 1, 0, random.choice(FORMATOS))

                if not posicao_valida(peca_atual, grade):
                    rodando = False

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False

            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_LEFT:
                    peca_atual.x -= 1
                    if not posicao_valida(peca_atual, grade):
                        peca_atual.x += 1
                elif evento.key == pygame.K_RIGHT:
                    peca_atual.x += 1
                    if not posicao_valida(peca_atual, grade):
                        peca_atual.x -= 1
                elif evento.key == pygame.K_DOWN:
                    peca_atual.y += 1
                    if not posicao_valida(peca_atual, grade):
                        peca_atual.y -= 1
                elif evento.key == pygame.K_UP:
                    formato_antigo = peca_atual.formato
                    peca_atual.rotacionar()
                    if not posicao_valida(peca_atual, grade):
                        peca_atual.formato = formato_antigo
                    else:
                        SOM_ROTACAO.play()

        # Renderizar peça na grade
        for y_idx, linha in enumerate(peca_atual.formato):
            for x_idx, bloco in enumerate(linha):
                if bloco:
                    grade[peca_atual.y + y_idx][peca_atual.x +
                                                x_idx] = peca_atual.cor

        desenhar_tela(TELA, grade, pontuacao)
        pygame.display.update()

    pygame.quit()


if __name__ == "__main__":
    main()
