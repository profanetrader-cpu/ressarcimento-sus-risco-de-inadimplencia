# Encaminha para ./tarefa, que é o ponto de entrada real.
# O hospedeiro precisa apenas de bash e de um motor de contêiner; `make` é conveniência,
# não requisito — ver o cabeçalho de ./tarefa.
ALVOS := ajuda tudo ambiente versoes verificar fatia shell limpar \
         congelar conformar qualidade reconciliar i1 publicar-instantaneo restaurar-instantaneo \
         integrar paineis composicao gradiente descritiva notebooks i2 \
         metrica-efeito estratificacao confronto criterios ativo-total i3 \
         ataque-numerador vies-selecao variavel-omitida excedente ordenacoes-da-fila i4 \
         publicar-tabelas
.PHONY: $(ALVOS) teste-ambiente
$(ALVOS):
	@./tarefa $@
teste-ambiente:
	@test -n "$(TITULO)" -a -n "$(DESCRICAO)" || { echo "uso: make teste-ambiente TITULO='...' DESCRICAO='...' [MAQUINA='...']"; exit 2; }
	@./tarefa teste-ambiente --titulo "$(TITULO)" --descricao "$(DESCRICAO)" $(if $(MAQUINA),--maquina "$(MAQUINA)",)
