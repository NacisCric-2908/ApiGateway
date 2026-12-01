// Solo el emisor. APIM, sus políticas, el entorno, ACR y su rol de lectura se gestionan por separado.
targetScope = 'resourceGroup'

param nombreApp string = 'rodar-tokens'
@description('Misma región que el entorno de Container Apps existente.')
param ubicacion string
param entornoResourceId string
@description('Login server completo del ACR, sin https://.')
param servidorRegistro string
@description('Imagen ya publicada en ese ACR, con etiqueta inmutable o digest.')
param imagenTokens string
@description('Identidad administrada asignada por el usuario, con permiso de pull en ACR.')
param identidadRegistroResourceId string

@secure()
@minLength(1)
param jwtPrivateKeyB64 string
@secure()
@minLength(1)
param clientesJson string
@secure()
@minLength(32)
param tokenIngressSecret string

param jwtIssuer string = 'rodar-gateway'
param jwtAudience string = 'rodar'
@minValue(1)
param tokenTtlS int = 300
@description('Permite alcanzar la app desde fuera del entorno; la red del entorno determina si el origen es privado o público.')
param ingressExterno bool = false
@minValue(0)
@maxValue(2)
param replicasMinimas int = 1

resource tokens 'Microsoft.App/containerApps@2024-03-01' = {
  name: nombreApp
  location: ubicacion
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identidadRegistroResourceId}': {}
    }
  }
  properties: {
    managedEnvironmentId: entornoResourceId
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: ingressExterno
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
      registries: [
        {
          server: servidorRegistro
          identity: identidadRegistroResourceId
        }
      ]
      secrets: [
        { name: 'jwt-private-key', value: jwtPrivateKeyB64 }
        { name: 'clientes-json', value: clientesJson }
        { name: 'token-ingress-secret', value: tokenIngressSecret }
      ]
    }
    template: {
      containers: [
        {
          name: 'tokens'
          image: imagenTokens
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'JWT_PRIVATE_KEY_B64', secretRef: 'jwt-private-key' }
            { name: 'CLIENTES_JSON', secretRef: 'clientes-json' }
            { name: 'TOKEN_INGRESS_SECRET', secretRef: 'token-ingress-secret' }
            { name: 'JWT_ISSUER', value: jwtIssuer }
            { name: 'JWT_AUDIENCE', value: jwtAudience }
            { name: 'TOKEN_TTL_S', value: string(tokenTtlS) }
            { name: 'LOG_LEVEL', value: 'info' }
          ]
          probes: [
            {
              type: 'Readiness'
              httpGet: {
                path: '/health'
                port: 8000
              }
              initialDelaySeconds: 3
              periodSeconds: 5
            }
          ]
        }
      ]
      scale: {
        minReplicas: replicasMinimas
        maxReplicas: 2
      }
    }
  }
}

output urlTokens string = 'https://${tokens.properties.configuration.ingress.fqdn}'
