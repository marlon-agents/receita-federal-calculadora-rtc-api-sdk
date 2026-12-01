"""Shared pytest fixtures for RFB RTC Gateway & SDK tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from rfb_rtc_gateway.app import create_app
from rfb_rtc_gateway.config import GatewaySettings

SAMPLE_NFSE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.00">
  <infNFSe Id="NFS355030820260615000000000000000000000000000042">
    <nNFSe>42</nNFSe>
    <dhProc>2026-06-15T14:30:00-03:00</dhProc>
    <dCompet>2026-06-01</dCompet>
    <xLocEmi>São Paulo</xLocEmi>
    <emit>
      <CNPJ>12345678000190</CNPJ>
      <IM>45678901</IM>
      <xNome>CLINICA TECNOLOGIA FISCAL LTDA</xNome>
      <enderNac>
        <xLgr>Av. Paulista, 1578</xLgr>
        <UF>SP</UF>
      </enderNac>
    </emit>
    <toma>
      <CNPJ>98765432000110</CNPJ>
      <xNome>INDUSTRIA PAULISTA DE SOFTWARE S.A.</xNome>
      <enderNac>
        <xLgr>Rua Funchal, 418 - São Paulo/SP</xLgr>
      </enderNac>
    </toma>
    <serv>
      <cServ>
        <cTribNac>01.07.01</cTribNac>
        <cNBS>115021000</cNBS>
        <xDescServ>Desenvolvimento de API Gateway tributário compatível com LC 214/2025 e NT 2026.005.</xDescServ>
      </cServ>
    </serv>
    <valores>
      <vServ>5000.00</vServ>
      <vDescIncond>0.00</vDescIncond>
      <vBC>5000.00</vBC>
      <pAliqAplic>2.00</pAliqAplic>
      <vISSQN>100.00</vISSQN>
      <vLiq>5000.00</vLiq>
    </valores>
    <IBSCBS>
      <CST>000</CST>
      <cClassTrib>000001</cClassTrib>
      <gIBSCBS>
        <vBC>5000.00</vBC>
        <gIBSUF>
          <pIBSUF>0.1000</pIBSUF>
          <vIBSUF>5.00</vIBSUF>
        </gIBSUF>
        <gIBSMun>
          <pIBSMun>0.0000</pIBSMun>
          <vIBSMun>0.00</vIBSMun>
        </gIBSMun>
        <gCBS>
          <pCBS>0.9000</pCBS>
          <vCBS>45.00</vCBS>
        </gCBS>
      </gIBSCBS>
    </IBSCBS>
  </infNFSe>
</NFSe>
"""


@pytest.fixture()
def sandbox_app():
    settings = GatewaySettings(rfb_mode="sandbox")
    return create_app(settings=settings)


@pytest.fixture()
def client(sandbox_app):
    with TestClient(sandbox_app) as test_client:
        yield test_client


@pytest.fixture()
def auth_client():
    settings = GatewaySettings(rfb_mode="sandbox", gateway_api_key="super-secret-rfb-key")
    app = create_app(settings=settings)
    with TestClient(app) as test_client:
        yield test_client
