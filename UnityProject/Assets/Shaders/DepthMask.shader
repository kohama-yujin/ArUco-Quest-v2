Shader "Custom/DepthMask"
{
    Properties
    {
        _RGBTexLeft ("RGB", 2D) = "white" {}
        _RGBTexRight ("RGB", 2D) = "white" {}
        _DepthTexLeft ("DepthRG16", 2D) = "black" {}
        _DepthTexRight ("DepthRG16", 2D) = "black" {}
        _MaxDepthMeters ("MaxDepthMeters", Float) = 10.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" }
        ZWrite On
        Blend SrcAlpha OneMinusSrcAlpha
        Cull Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            
            #pragma multi_compile_instancing
            #pragma multi_compile _ UNITY_SINGLE_PASS_STEREO
            #pragma multi_compile _ STEREOSCOPIC_ON
            
            #include "UnityCG.cginc"

            sampler2D _RGBTexLeft;
            sampler2D _RGBTexRight;
            sampler2D _DepthTexLeft;
            sampler2D _DepthTexRight;
            float _MaxDepthMeters;

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert(appdata v)
            {
                UNITY_SETUP_INSTANCE_ID(v);

                v2f o;
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                
                return o;
            }

            // Decode RG16 → meters
            float DecodeDepthMetersLeft(float2 uv)
            {
                float4 c = tex2D(_DepthTexLeft, uv);

                // WebRTC受信テクスチャが *_SRGB の場合、サンプリング時に sRGB→Linear 変換されて
                // バイト値として復元できなくなるので、ここで Linear→sRGB をかけて元の8bitに近い値へ戻す。
                float r = LinearToGammaSpace(c.r);
                float g = LinearToGammaSpace(c.g);

                // 8bit値に変換
                // 一番近い整数に変換
                float highByte = floor(saturate(r) * 255.0 + 0.5);
                float lowByte  = floor(saturate(g) * 255.0 + 0.5);
                float depth16 = highByte * 256.0 + lowByte;

                // 16bit値をmetersに変換
                return depth16 / 65535.0 * _MaxDepthMeters;
            }

            float DecodeDepthMetersRight(float2 uv)
            {
                float4 c = tex2D(_DepthTexRight, uv);
                float r = LinearToGammaSpace(c.r);
                float g = LinearToGammaSpace(c.g);

                float highByte = floor(saturate(r) * 255.0 + 0.5);
                float lowByte  = floor(saturate(g) * 255.0 + 0.5);
                float depth16 = highByte * 256.0 + lowByte;

                return depth16 / 65535.0 * _MaxDepthMeters;
            }

            fixed4 frag(v2f i, out float outDepth : SV_Depth) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

                float depthMeters;
                fixed4 col;

                #ifdef STEREOSCOPIC_ON
                    if (unity_StereoEyeIndex == 0)
                    {
                        col = tex2D(_RGBTexLeft, i.uv);
                        depthMeters = DecodeDepthMetersLeft(i.uv);
                    }
                    else
                    {
                        col = tex2D(_RGBTexRight, i.uv);
                        depthMeters = DecodeDepthMetersRight(i.uv);
                    }

                #else
                    col = tex2D(_RGBTexLeft, i.uv);
                    depthMeters = DecodeDepthMetersLeft(i.uv);

                #endif
                // 念のため 0割り防止
                if(depthMeters < 0.01) depthMeters = 0.01;

                outDepth = (1.0 / depthMeters - _ZBufferParams.w) / _ZBufferParams.z;

                return col;
            }
            ENDCG
        }
    }
}
