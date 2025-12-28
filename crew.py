import os
import re
from typing import Optional, List, Dict, Any
from crewai import Crew

from agents.promotion import build_promotion_agent
from agents.order import build_order_agent
from agents.status import build_status_agent
from tasks.tasks import promotion_task, order_task, status_task
from tools import price_reader, sop_reader, supabase
from tools import faq
from tools.model_provider import ModelProvider
from tools.guardrails import GuardRails
from tools.conditional_router import ConditionalRouter
from tools.response_merger import ResponseMerger


def build_llm(provider: str = None):
    """Build LLM instance with fallback support."""
    return ModelProvider.build(provider)


def run_with_multi_model(
    agent_builder,
    task_builder,
    task_context,
    providers: List[str] = None,
    merge_strategy: str = "best",
) -> str:
    """
    Run an agent task with multiple models and merge responses.
    
    Args:
        agent_builder: Function to build the agent
        task_builder: Function to build the task
        task_context: Context data for the task
        providers: List of model providers to use
        merge_strategy: How to merge responses ('best', 'concat', 'vote')
        
    Returns:
        Merged response text
    """
    if providers is None:
        # Start with configured provider, then others. Skip Gemini if the client isn't installed.
        env_provider = os.getenv("MODEL_PROVIDER", ModelProvider.OPENAI).lower()
        ordered = [env_provider, ModelProvider.OPENAI, ModelProvider.GEMINI, ModelProvider.OLLAMA]
        try:
            from tools.model_provider import ChatGoogleGenerativeAI  # type: ignore
            if ChatGoogleGenerativeAI is None:
                ordered = [m for m in ordered if m != ModelProvider.GEMINI]
        except Exception:
            ordered = [m for m in ordered if m != ModelProvider.GEMINI]
        # Deduplicate while preserving order
        seen = set()
        providers = []
        for p in ordered:
            if p not in seen:
                providers.append(p)
                seen.add(p)
    
    responses = []
    
    for provider in providers:
        try:
            llm = build_llm(provider)
            agent = agent_builder(llm)
            task = task_builder(agent, *task_context) if isinstance(task_context, tuple) else task_builder(agent, task_context)
            crew = Crew(agents=[agent], tasks=[task])
            result = crew.kickoff()
            
            # Validate output
            validation = GuardRails.validate_output(result)
            
            responses.append({
                "provider": provider,
                "text": result,
                "quality_score": validation["quality_score"],
            })
        except Exception as e:
            print(f"Warning: {provider} failed: {e}")
            continue
    
    if not responses:
        raise RuntimeError("All models failed to generate responses")
    
    # Merge responses
    return ResponseMerger.merge_responses(responses, strategy=merge_strategy)
def run_promotion(text: str = "promo", use_multi: bool = False) -> str:
    """
    Run promotion agent with optional multi-model support.
    
    Args:
        text: User's message (for routing analysis)
        use_multi: Whether to use multiple models
    """
    promo_text = sop_reader.get_today_promo()
    products = price_reader.list_products()
    
    # Quick deterministic FAQ mapping to avoid generic promo replies
    def _faq_response(msg: str) -> Optional[str]:
        t = (msg or "").lower()
        faq = [
            (["siapa kamu", "siapa anda"], "Halo! Saya asisten AI PT Lembang Dairy Farm untuk produk Susu Sehatku."),
            (["apa itu susu sehatku", "jelaskan susu sehatku", "deskripsi susu sehatku"], "Susu Sehatku adalah susu sapi murni berkualitas tinggi dari peternakan lokal di Lembang, diproses dengan pasteurisasi modern tanpa pengawet. Info: https://sususehatku.id/produk"),
            (["berapa harga", "harga susu sehatku", "harga susu"], "Harga mulai dari sekitar Rp18.000 per liter untuk varian Full Cream. Paket hemat dan langganan: https://sususehatku.id/shop"),
            (["varian apa", "rasa apa", "ada rasa apa"], "Varian rasa: Full Cream, Low Fat, Cokelat, Stroberi, Matcha. Cek: https://sususehatku.id/varian"),
            (["cara minum", "bagaimana cara minum", "cara konsumsi"], "Minum 2 kali sehari (pagi dan malam), simpan di 0–4°C, habiskan maksimal 3 hari setelah dibuka."),
            (["kandungan gizi", "nutrisi", "protein", "kalsium"], "Setiap 250ml ±8g protein, 300mg kalsium, serta vitamin D dan B12."),
            (["asal susu", "dari mana susu"], "Berasal dari peternakan Lembang Dairy Farm, Jawa Barat, diawasi ahli nutrisi dan dokter hewan."),
            (["dikirim ke", "kirim ke luar", "pengiriman"], "Bisa dikirim ke seluruh Indonesia dengan cold chain 2–5°C agar tetap segar."),
            (["aman untuk anak", "aman untuk balita"], "Aman untuk anak usia >1 tahun, bebas bahan kimia, bersertifikat BPOM dan Halal MUI."),
            (["langganan", "berlangganan"], "Bisa langganan bulanan lebih hemat. Daftar di https://sususehatku.id/langganan"),
            (["promo", "diskon"], "Promo bulan ini: Beli 2 Gratis 1 untuk varian tertentu. Detail: https://sususehatku.id/promo"),
            (["beli di mana", "beli dimana", "marketplace", "tokopedia", "shopee", "indomaret", "alfamart"], "Tersedia di Indomaret, Alfamart, Tokopedia, Shopee, dan https://sususehatku.id"),
            (["refund", "pengembalian", "rusak", "basi"], "Ajukan refund dengan bukti foto via https://sususehatku.id/refund atau support@sususehatku.id"),
            (["reseller", "kemitraan", "distributor"], "Program reseller/distributor dibuka. Daftar di https://sususehatku.id/reseller"),
        ]
        for keywords, answer in faq:
            if any(k in t for k in keywords):
                return answer
        return None

    quick = faq.match_faq(text) or _faq_response(text)
    if quick:
        return GuardRails.sanitize_for_display(quick)

    if use_multi:
        return run_with_multi_model(
            build_promotion_agent,
            promotion_task,
            (text, promo_text, products),
            merge_strategy="best",
        )
    
    # Single model execution
    routing = ConditionalRouter.analyze_message(text, "promotion")
    llm = build_llm(routing["recommended_model"])
    agent = build_promotion_agent(llm)
    task = promotion_task(agent, text, promo_text, products)
    crew = Crew(agents=[agent], tasks=[task])
    result = crew.kickoff()
    # Default fallback reply in Bahasa Indonesia if parsing fails
    fallback_reply = (
        f"Halo! Saya asisten AI PT Lembang Dairy Farm untuk produk Susu Sehatku. "
        f"Promo hari ini: {promo_text}"
    )

    def _extract_reply(val):
        import json, re
        if val is None:
            return None
        # If CrewAI returns a TaskResult-like object
        for attr in ("output", "result", "raw"):
            if hasattr(val, attr):
                candidate = getattr(val, attr)
                if isinstance(candidate, dict) and "reply" in candidate:
                    return candidate.get("reply")
                if isinstance(candidate, str):
                    try:
                        parsed = json.loads(candidate)
                        if isinstance(parsed, dict) and "reply" in parsed:
                            return parsed.get("reply")
                    except Exception:
                        pass
        # Dict
        if isinstance(val, dict) and "reply" in val:
            return val.get("reply")
        # JSON string
        if isinstance(val, str):
            try:
                parsed = json.loads(val)
                if isinstance(parsed, dict) and "reply" in parsed:
                    return parsed.get("reply")
            except Exception:
                pass
            m = re.search(r'"reply"\\s*:\\s*"([^"]*)"', val, flags=re.DOTALL)
            if m:
                return m.group(1)
        return None

    reply_text = _extract_reply(result)
    if reply_text:
        return GuardRails.sanitize_for_display(reply_text)

    # If model returned plain text, pass it through; otherwise use fallback
    if isinstance(result, str) and result.strip():
        return GuardRails.sanitize_for_display(result)

    return GuardRails.sanitize_for_display(fallback_reply)


def run_order(
    user_id: str,
    product: str,
    qty: int,
    text: str = "",
    use_multi: bool = False,
    customer_name: str = "",
    address: str = "",
    notes: str = "",
    chat_id: str = "",
    telegram_username: str = "",
) -> str:
    """
    Run order agent with validation and optional multi-model support.
    
    Args:
        user_id: User identifier
        product: Product name
        qty: Quantity
        text: Original user message (for routing)
        use_multi: Whether to use multiple models
    """
    price = price_reader.get_price(product)
    if price is None:
        products = ", ".join(sorted(price_reader.list_products().keys()))
        return f"Sorry, we don't have '{product}'. Available: {products}."

    extra = {
        "customer_name": customer_name,
        "address": address,
        "notes": notes,
        "chat_id": chat_id,
        "telegram_username": telegram_username,
    }
    record = supabase.create_order(user_id=user_id, product=product, qty=qty, price_each=price, extra=extra)
    
    if use_multi:
        return run_with_multi_model(
            build_order_agent,
            order_task,
            record,
            merge_strategy="best",
        )
    
    # Single model execution
    routing = ConditionalRouter.analyze_message(text or f"order {qty} {product}", "order")
    llm = build_llm(routing["recommended_model"])
    agent = build_order_agent(llm)
    task = order_task(agent, record)
    crew = Crew(agents=[agent], tasks=[task])
    result = crew.kickoff()
    
    # Validate and sanitize
    return GuardRails.sanitize_for_display(result)


def run_status(user_id: str, order_id: Optional[str] = None, text: str = "status", use_multi: bool = False) -> str:
    """
    Run status agent with optional multi-model support.
    
    Args:
        user_id: User identifier
        order_id: Optional specific order ID
        text: Original user message (for routing)
        use_multi: Whether to use multiple models
    """
    order = supabase.get_order(order_id) if order_id else supabase.get_latest_order_for_user(user_id)
    if not order:
        return "Saya belum menemukan pesanan Anda. Silakan lakukan pemesanan dulu atau berikan order_id yang valid."

    # Deterministic status reply (hindari respons LLM yang melenceng)
    oid = order.get("order_id", order.get("id", ""))
    product = order.get("product", "")
    qty = order.get("qty", order.get("quantity", 0))
    total = order.get("total", order.get("total_price", 0))
    delivery_status = order.get("delivery_status") or order.get("status") or "menunggu"
    payment_status = order.get("payment_status", "waiting_verification")

    reply = (
        f"Status order Anda {oid}:\n"
        f"- Produk: {product} x {qty}\n"
        f"- Total: Rp{total:,}\n"
        f"- Pembayaran: {payment_status}\n"
        f"- Pengiriman: {delivery_status}"
    )
    return GuardRails.sanitize_for_display(reply)
