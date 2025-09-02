import streamlit as st
import pandas as pd
from datetime import datetime
import io

# Configuração da página
st.set_page_config(
    page_title="Mapeamento de Oportunidades Tributárias",
    page_icon="📊",
    layout="wide"
)

# CSS personalizado
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
    }
    .opportunity-card {
        background: #f8fafc;
        padding: 1.5rem;
        border-radius: 8px;
        border-left: 4px solid #3b82f6;
        margin-bottom: 1rem;
    }
    .group-header {
        background: #e2e8f0;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        font-weight: bold;
        color: #1e293b;
    }
    .doc-list {
        background: #fff;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

# Dados das perguntas
QUESTIONS_DATA = [
    {"id": "lucro_real", "text": "1. Contribuinte esteve enquadrado no LUCRO REAL nos últimos 5 anos?", "options": ["SIM", "NÃO"]},
    {"id": "lucro_presumido", "text": "2. Contribuinte esteve enquadrado no LUCRO PRESUMIDO nos últimos 5 anos?", "options": ["SIM", "NÃO"]},
    {"id": "simples_nacional", "text": "3. Contribuinte esteve enquadrado no SIMPLES NACIONAL nos últimos 5 anos?", "options": ["SIM", "NÃO"]},
    {"id": "segmento", "text": "4. Qual o segmento de atuação da empresa?", "options": ["INDÚSTRIA", "COMÉRCIO", "SERVIÇOS", "AGRO", "TRANSPORTE"]},
    {"id": "importacoes", "text": "5. Contribuinte realizou IMPORTAÇÕES?", "options": ["SIM", "NÃO"]},
    {"id": "exportacoes", "text": "6. Contribuinte realizou EXPORTAÇÕES?", "options": ["SIM", "NÃO"]},
    {"id": "cnd", "text": "7. Contribuinte possui CERTIDÃO NEGATIVA de débitos?", "options": ["SIM", "NÃO"]},
    {"id": "acoes_judiciais", "text": "8. Possui AÇÕES JUDICIAIS tributárias em andamento?", "options": ["SIM", "NÃO"]},
    {"id": "parcelamentos", "text": "9. Possui PARCELAMENTOS tributários ativos?", "options": ["SIM", "NÃO"]},
    {"id": "auto_infracao", "text": "10. Possui AUTO DE INFRAÇÃO em aberto?", "options": ["SIM", "NÃO"]},
    {"id": "debitos_federais", "text": "11. Possui DÉBITOS FEDERAIS em aberto?", "options": ["SIM", "NÃO"]},
    {"id": "debitos_estaduais", "text": "12. Possui DÉBITOS ESTADUAIS em aberto?", "options": ["SIM", "NÃO"]},
]

# Dados das oportunidades
OPPORTUNITIES_DATA = {
    "piscofins_icms": {
        "group": "01 - PIS/COFINS",
        "name": "Exclusão de ICMS da BC do PIS/COFINS",
        "criteria": {"any": ["lucro_real", "lucro_presumido"]},
        "summary": "Conhecida como a 'Tese do Século', o STF decidiu que o ICMS não compõe o faturamento da empresa, não devendo, portanto, ser incluído na base de cálculo do PIS e da COFINS. Isso gera o direito à restituição dos valores pagos a maior nos últimos 5 anos e à redução da carga tributária futura.",
        "docs": [
            "SPED Contribuições (EFD Contribuições) dos últimos 60 meses.",
            "SPED Fiscal (EFD ICMS/IPI) dos últimos 60 meses.",
            "Notas fiscais de saída (DANFEs) por amostragem.",
            "Memória de cálculo dos valores recolhidos (se houver)."
        ],
        "priority": "ALTA",
        "impact": "R$ 500.000 a R$ 2.000.000"
    },
    "piscofins_insumos": {
        "group": "01 - PIS/COFINS",
        "name": "Créditos sobre Insumos (Essencialidade)",
        "criteria": {"all": ["lucro_real"]},
        "summary": "O STJ ampliou o conceito de insumo para fins de crédito de PIS/COFINS. Agora, todos os bens e serviços que sejam essenciais ou relevantes para a atividade principal da empresa podem gerar crédito, mesmo que não estejam diretamente ligados à produção. Isso inclui despesas com marketing, fretes, EPIs, entre outros.",
        "docs": [
            "SPED Contribuições (EFD Contribuições) dos últimos 60 meses.",
            "Plano de contas contábil e razão analítico das contas de despesa.",
            "Notas fiscais de aquisição de bens e serviços que possam ser enquadrados como insumo."
        ],
        "priority": "MÉDIA",
        "impact": "R$ 100.000 a R$ 800.000"
    },
    "icms_ciap": {
        "group": "02 - ICMS",
        "name": "Crédito de ICMS - CIAP (Ativo Permanente)",
        "criteria": {"any": ["lucro_real", "lucro_presumido"]},
        "summary": "Empresas que adquirem bens para o ativo imobilizado (máquinas, equipamentos, veículos) utilizados na produção ou prestação de serviços tributados pelo ICMS têm direito a se creditar do imposto, de forma fracionada em 48 meses, através do Controle de Crédito de ICMS do Ativo Permanente (CIAP).",
        "docs": [
            "Livro CIAP (Bloco G do SPED Fiscal).",
            "Notas fiscais de aquisição de ativo imobilizado.",
            "SPED Fiscal (EFD ICMS/IPI) dos últimos 60 meses."
        ],
        "priority": "MÉDIA",
        "impact": "R$ 50.000 a R$ 300.000"
    },
    "icms_st": {
        "group": "02 - ICMS",
        "name": "Ressarcimento ICMS-ST (Revenda)",
        "criteria": {"any": ["lucro_real", "lucro_presumido", "simples_nacional"]},
        "summary": "Quando a empresa vende um produto (sujeito à Substituição Tributária) por um valor inferior à base de cálculo presumida do ICMS-ST, ou quando a venda final não ocorre, ela tem o direito de solicitar o ressarcimento do imposto pago a maior na etapa anterior.",
        "docs": [
            "Arquivos XML de notas fiscais de entrada e saída.",
            "Inventário de estoque dos produtos sujeitos à ST.",
            "SPED Fiscal (EFD ICMS/IPI), se aplicável."
        ],
        "priority": "BAIXA",
        "impact": "R$ 20.000 a R$ 200.000"
    },
    "passivo_defesa_auto": {
        "group": "03 - GESTÃO DO PASSIVO",
        "name": "Defesas de Autos de Infração (FEDERAL/ESTADUAL)",
        "criteria": {"all": ["auto_infracao"]},
        "summary": "Análise técnica e jurídica de autos de infração recebidos para identificar nulidades, erros de cálculo ou interpretação equivocada da legislação. O objetivo é apresentar uma defesa ou impugnação robusta para cancelar ou reduzir significativamente o valor da multa e do tributo exigido.",
        "docs": [
            "Cópia integral do Auto de Infração e seus anexos.",
            "Termos de fiscalização e intimações recebidas.",
            "Documentos contábeis e fiscais do período autuado."
        ],
        "priority": "ALTA",
        "impact": "Valor do auto de infração"
    },
    "passivo_transacoes": {
        "group": "03 - GESTÃO DO PASSIVO",
        "name": "Transações Tributárias Abertas (FEDERAL/ESTADUAL)",
        "criteria": {"any": ["debitos_federais", "debitos_estaduais"]},
        "summary": "A transação tributária é uma forma de negociação de débitos inscritos em dívida ativa, que permite a concessão de descontos em juros e multas, além de prazos de pagamento estendidos. A análise consiste em verificar a elegibilidade do contribuinte e a vantajosidade das condições oferecidas pelo Fisco.",
        "docs": [
            "Relatório de Situação Fiscal (e-CAC, Regularize, SEFAZ).",
            "Detalhamento dos débitos inscritos em dívida ativa.",
            "Balanços e DREs para comprovação da capacidade de pagamento."
        ],
        "priority": "ALTA",
        "impact": "30% a 70% de desconto nos débitos"
    }
}

def check_condition(condition, answers):
    """Verifica se uma condição é atendida baseada nas respostas"""
    if ":" in condition:
        key, value = condition.split(":")
        return answers.get(key) == value
    return answers.get(condition) == "SIM"

def get_applicable_opportunities(answers):
    """Retorna as oportunidades aplicáveis baseadas nas respostas"""
    applicable = []
    
    for opp_id, opp_data in OPPORTUNITIES_DATA.items():
        criteria = opp_data["criteria"]
        
        if "any" in criteria:
            if any(check_condition(c, answers) for c in criteria["any"]):
                applicable.append((opp_id, opp_data))
        elif "all" in criteria:
            if all(check_condition(c, answers) for c in criteria["all"]):
                applicable.append((opp_id, opp_data))
    
    return applicable

def generate_report_pdf(client_data, opportunities):
    """Gera um relatório em formato de texto para download"""
    report = f"""
RELATÓRIO DE MAPEAMENTO DE OPORTUNIDADES TRIBUTÁRIAS

DADOS DO CLIENTE:
Cliente: {client_data['nome']}
CNPJ: {client_data['cnpj']}
Data: {client_data['data']}

OPORTUNIDADES IDENTIFICADAS:
{'='*50}

"""
    
    grouped = {}
    for opp_id, opp_data in opportunities:
        group = opp_data['group']
        if group not in grouped:
            grouped[group] = []
        grouped[group].append((opp_id, opp_data))
    
    for group_name, items in grouped.items():
        report += f"\n{group_name}\n{'-'*len(group_name)}\n"
        
        for opp_id, opp_data in items:
            report += f"""
TESE: {opp_data['name']}
PRIORIDADE: {opp_data['priority']}
IMPACTO ESTIMADO: {opp_data['impact']}

RESUMO:
{opp_data['summary']}

DOCUMENTOS NECESSÁRIOS:
"""
            for doc in opp_data['docs']:
                report += f"• {doc}\n"
            
            report += "\n" + "="*80 + "\n"
    
    return report

# Interface principal
def main():
    # Cabeçalho
    st.markdown("""
    <div class="main-header">
        <h1>📊 Mapeamento de Oportunidades Tributárias</h1>
        <p>Sistema para identificação automatizada de teses tributárias aplicáveis</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Dados do cliente
    st.subheader("📋 Dados do Cliente")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        cliente_nome = st.text_input("Nome da Empresa", "EXEMPLO EMPRESA LTDA")
    with col2:
        cliente_cnpj = st.text_input("CNPJ", "01.123.456/0001-78")
    with col3:
        data_analise = st.date_input("Data da Análise", datetime.now())
    
    st.divider()
    
    # Layout em duas colunas
    col_questions, col_opportunities = st.columns([1, 1])
    
    with col_questions:
        st.subheader("❓ Questionário de Mapeamento")
        
        # Inicializar respostas no session state
        if 'answers' not in st.session_state:
            st.session_state.answers = {}
        
        # Renderizar perguntas
        for question in QUESTIONS_DATA:
            st.markdown(f"**{question['text']}**")
            
            # Radio buttons em linha horizontal
            answer = st.radio(
                "",
                question['options'],
                key=question['id'],
                horizontal=True,
                index=None
            )
            
            if answer:
                st.session_state.answers[question['id']] = answer
            
            st.markdown("---")
    
    with col_opportunities:
        st.subheader("💡 Oportunidades Identificadas")
        
        # Obter oportunidades aplicáveis
        if st.session_state.answers:
            opportunities = get_applicable_opportunities(st.session_state.answers)
            
            if opportunities:
                # Agrupar por categoria
                grouped = {}
                for opp_id, opp_data in opportunities:
                    group = opp_data['group']
                    if group not in grouped:
                        grouped[group] = []
                    grouped[group].append((opp_id, opp_data))
                
                # Renderizar oportunidades agrupadas
                selected_opportunities = []
                
                for group_name, items in grouped.items():
                    st.markdown(f'<div class="group-header">{group_name}</div>', unsafe_allow_html=True)
                    st.markdown("<br>", unsafe_allow_html=True)
                    
                    for opp_id, opp_data in items:
                        # Checkbox para seleção
                        if st.checkbox(f"**{opp_data['name']}**", key=f"select_{opp_id}"):
                            selected_opportunities.append((opp_id, opp_data))
                        
                        # Card com informações
                        priority_color = {
                            "ALTA": "🔴",
                            "MÉDIA": "🟡", 
                            "BAIXA": "🟢"
                        }
                        
                        st.markdown(f"""
                        <div class="opportunity-card">
                            <p><strong>Prioridade:</strong> {priority_color.get(opp_data['priority'], '⚪')} {opp_data['priority']}</p>
                            <p><strong>Impacto:</strong> {opp_data['impact']}</p>
                            <p><strong>Resumo:</strong> {opp_data['summary'][:150]}...</p>
                        </div>
                        """, unsafe_allow_html=True)
                
                # Botão para gerar relatório
                if selected_opportunities:
                    st.divider()
                    if st.button("📄 Gerar Relatório Detalhado", type="primary"):
                        st.session_state.selected_opps = selected_opportunities
                        st.session_state.client_data = {
                            'nome': cliente_nome,
                            'cnpj': cliente_cnpj,
                            'data': str(data_analise)
                        }
                        st.rerun()
            else:
                st.info("🔍 Responda às perguntas para identificar oportunidades aplicáveis.")
        else:
            st.info("👆 Complete o questionário ao lado para ver as oportunidades.")
    
    # Seção do Relatório
    if hasattr(st.session_state, 'selected_opps') and st.session_state.selected_opps:
        st.divider()
        st.subheader("📑 Relatório de Análise Preliminar")
        
        # Botões de ação
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🖨️ Baixar Relatório"):
                report_text = generate_report_pdf(
                    st.session_state.client_data, 
                    st.session_state.selected_opps
                )
                
                st.download_button(
                    label="📥 Download do Relatório",
                    data=report_text,
                    file_name=f"relatorio_tributario_{cliente_cnpj.replace('.', '').replace('/', '').replace('-', '')}.txt",
                    mime="text/plain"
                )
        
        with col2:
            if st.button("🔄 Nova Análise"):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
        
        # Exibir relatório detalhado
        grouped = {}
        for opp_id, opp_data in st.session_state.selected_opps:
            group = opp_data['group']
            if group not in grouped:
                grouped[group] = []
            grouped[group].append((opp_id, opp_data))
        
        for group_name, items in grouped.items():
            st.markdown(f"### {group_name}")
            
            for opp_id, opp_data in items:
                with st.expander(f"📋 {opp_data['name']}", expanded=True):
                    st.markdown(f"**Prioridade:** {opp_data['priority']}")
                    st.markdown(f"**Impacto Estimado:** {opp_data['impact']}")
                    st.markdown(f"**Resumo da Tese:**")
                    st.write(opp_data['summary'])
                    
                    st.markdown("**Documentos Necessários:**")
                    st.markdown('<div class="doc-list">', unsafe_allow_html=True)
                    for doc in opp_data['docs']:
                        st.markdown(f"• {doc}")
                    st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()
