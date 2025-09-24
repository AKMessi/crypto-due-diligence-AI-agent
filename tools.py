import os
import pandas as pd
import requests
from langchain.tools import tool
from pycoingecko import CoinGeckoAPI
from datetime import datetime, timedelta

cg = CoinGeckoAPI()


@tool
def get_asset_platform_info(coin_id: str) -> str:
    """
    Fetches the primary blockchain platform for a given cryptocurrency using its CoinGecko ID.
    This tool is used to identify which blockchain the token primarily operates on (e.g., 'ethereum', 'solana').
    """

    try:
        data = cg.get_coin_by_id(id=coin_id, localization='false', tickers='false', market_data='false',
                                 community_data='false', developer_data='false', sparkline='false')
        
        platform = data.get('asset_platform_id')

        if not platform:
            return f"Could not determine the asset platform for coin_id '{coin_id}'."
        
        return f"The primary asset platform for {coin_id} is {platform}."
    
    except Exception as e:
        return f"An error occured while fetching asset platform info: {e}"
    


@tool
def get_market_data(coin_id: str) -> str:
    """
    Fetches current market data for a given cryptocurrency using its CoinGecko ID.
    This includes price, market cap, and 24 hour trading volume.
    Use this to get a general overview of the coin's market performance.
    """

    try:
        data = cg.get_coin_by_id(
            id=coin_id,
            localization='false',
            tickers='false',
            market_data='true',
            community_data='false',
            developer_data='false',
            sparkline='false'
        )

        if not data:
            return f"Error finding data for coin id: '{coin_id}'."
        
        market_data = data.get('market_data', {})
        price = market_data.get('current_price', {}).get('usd', 'N/A')
        market_cap = market_data.get('market_cap', {}).get('usd', 'N/A')
        total_volume = market_data.get('total_volume', {}).get('usd', 'N/A')

        if market_cap == 'N/A' or total_volume == 'N/A' or price == 'N/A':
            return f"Could not retrieve full market data for {coin_id}. Some data is missing."
        
        return(
            f"Market Data for {data.get('name', coin_id)} ({data.get('symbol', '').upper()}):\n"
            f"- Current Price: ${price:,.2f}\n"
            f"- Market Cap: ${market_cap:,.2f}\n"
            f"- 24h Trading Volume: ${total_volume:,.2f}"
        )
    
    except Exception as e:
        return f"An error occured while fetching market data from CoinGecko: {e}"
    

@tool
def get_supply_data(coin_id: str) -> str:
    """
    Fetches and analyzes the token supply data for a given cryptocurrency using its CoinGecko ID.
    It retrieves circulating supply, total supply, and max supply to identify potential inflation risks
    and the percentage of tokens not yet on the market.
    """
    try:
        data = cg.get_coin_by_id(
            id=coin_id,
            localization='false',
            tickers='false',
            market_data='true',
            community_data='false',
            developer_data='false',
            sparkline='false'
        )

        if not data:
            return f"Error: Could not find data for coin_id '{coin_id}'."
        
        market_data = data.get('market_data', {})
        circulating_supply = market_data.get('circulating_supply')
        total_supply = market_data.get('total_supply')
        max_supply = market_data.get('max_supply')

        if not circulating_supply or not total_supply:
            return f"Supply data for {data.get('name', coin_id)} is incomplete or unavailable."
        
        percent_in_circulation = (circulating_supply / total_supply) * 100

        report = (
            f"Token Supply Analysis for {data.get('name', coin_id)}:\n"
            f"- Circulating Supply: {circulating_supply:,.0f}\n"
            f"- Total Supply: {total_supply:,.0f}\n"
            f"- Max Supply: {'{:,.0f}'.format(max_supply) if max_supply else 'Not Capped'}\n"
            f"- Percentage in Circulation: {percent_in_circulation:.2f}%\n"
        )

        if percent_in_circulation < 60:
            report += (
                "\nWARNING: A significant portion (over 40%) of the total supply is not in circulation. "
                "This can indicate large holdings by the team, foundation, or unreleased tokens "
                "that could create future sell pressure and dilute the value for current holders."
            )
        else:
            report += "\nINFO: A majority of the token supply is currently in circulation."

        return report

    except Exception as e:
        return f"An error occurred during supply data analysis from CoinGecko: {e}"
        
@tool
def get_holder_analysis(chain_name: str, token_address: str) -> str:
    """
    Analyzes top token holder concentration for a given token on a specific blockchain
    using the Sim by Dune API. This is the primary tool for all on-chain holder analysis.
    Requires the 'chain_name' (e.g., 'ethereum', 'solana', 'polygon-pos') and the 'token_address'.
    """
    api_key = os.getenv("SIM_API_KEY")
    if not api_key:
        return "Error: Sim by Dune API key (SIM_API_KEY) not found."

    chain_map = {
        # EVM Chains
        "ethereum": {"family": "evm", "id": "1"},
        "bnb": {"family": "evm", "id": "56"},
        "polygon-pos": {"family": "evm", "id": "137"},
        "avalanche": {"family": "evm", "id": "43114"},
        "arbitrum-one": {"family": "evm", "id": "42161"},
        "optimistic-ethereum": {"family": "evm", "id": "10"},
        "base": {"family": "evm", "id": "8453"},
        "fantom": {"family": "evm", "id": "250"},
        "gnosis": {"family": "evm", "id": "100"},
        "celo": {"family": "evm", "id": "42220"},
        "blast": {"family": "evm", "id": "81457"},
        "linea": {"family": "evm", "id": "59144"},
        "zksync": {"family": "evm", "id": "324"},
        
        # Non-EVM Chains
        "solana": {"family": "solana", "id": "mainnet"}
    }
    
    if chain_name not in chain_map:
        return f"Error: The chain '{chain_name}' is not supported by this tool's current configuration."
    
    config = chain_map[chain_name]
    chain_family = config['family']
    chain_id = config['id']

    try:
        url = f"https://api.sim.dune.com/v1/{chain_family}/token-holders/{chain_id}/{token_address}"
        headers = {'X-Sim-Api-Key': api_key}
        params = {'limit': 10}
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code != 200:
            return f"Error fetching from Sim by Dune for {chain_name}. Status: {response.status_code}. Response: {response.text}"

        data = response.json()
        holders = data.get("holders", [])
        
        if not holders:
            return f"No holder data found for token {token_address} on {chain_name}."

        total_supply_raw = holders[0].get('total_supply')
        decimals = int(holders[0].get('contract_decimals', 18))

        if total_supply_raw is None:
            cg_url = f"https://api.coingecko.com/api/v3/coins/{chain_name}/contract/{token_address}"
            cg_response = requests.get(cg_url)
            if cg_response.status_code == 200:
                cg_total_supply = cg_response.json().get('market_data', {}).get('total_supply')
                if cg_total_supply:
                    total_supply_raw = cg_total_supply * (10 ** decimals)
                else:
                    return f"Error: Fallback to CoinGecko succeeded, but it also did not have total supply for {token_address}."
            else:
                 return f"Error: Total supply for {token_address} was 'None' from Sim API, and CoinGecko fallback failed."

        total_supply_float = float(total_supply_raw)
        if total_supply_float == 0:
            return "Error: Total supply reported as zero, cannot calculate concentration."

        top_10_balance_raw = sum(float(h.get('balance', 0)) for h in holders)
        
        concentration_percentage = (top_10_balance_raw / total_supply_float) * 100
        
        top_10_balance_adjusted = top_10_balance_raw / (10 ** decimals)

        report = (
            f"On-Chain Holder Analysis ({chain_name.title()}):\n"
            f"- Top 10 Wallets hold: {top_10_balance_adjusted:,.2f} tokens.\n"
            f"- This represents {concentration_percentage:.2f}% of the total supply.\n"
        )

        if concentration_percentage > 20:
            report += "\nWARNING: High concentration of tokens among top holders."
        else:
            report += "\nINFO: Token distribution appears relatively decentralized."
            
        return report

    except Exception as e:
        return f"An unexpected error occurred during on-chain analysis: {e}"

@tool
def get_tvl_analysis(protocol_slug: str) -> str:
    """
    Fetches and analyzes the Total Value Locked (TVL) for a given DeFi protocol using its DeFiLlama slug.
    It provides the current TVL and manually calculates the trend over the last 7 and 30 days.
    """
    try:
        url = f"https://api.llama.fi/protocol/{protocol_slug}"
        response = requests.get(url)

        if response.status_code != 200:
            return f"Error fetching TVL data for {protocol_slug}. Status: {response.status_code}. Response: {response.text}"

        data = response.json()

        historical_tvl = data.get('tvl')
        if not historical_tvl or not isinstance(historical_tvl, list) or len(historical_tvl) == 0:
            return f"TVL data for {protocol_slug} is missing or in an unexpected format."

        # last entry is the most recent one
        current_tvl = historical_tvl[-1]['totalLiquidityUSD']

        # manually calculate the trend
        now = datetime.fromtimestamp(historical_tvl[-1]['date'])
        ts_7_days_ago = (now - timedelta(days=7)).timestamp()
        ts_30_days_ago = (now - timedelta(days=30)).timestamp()

        tvl_7_days_ago = None
        tvl_30_days_ago = None

        # find the closest data point to 7 and 30 days ago
        for entry in reversed(historical_tvl):
            timestamp = int(entry['date'])
            if timestamp <= ts_7_days_ago and tvl_7_days_ago is None:
                tvl_7_days_ago = entry['totalLiquidityUSD']
            if timestamp <= ts_30_days_ago and tvl_30_days_ago is None:
                tvl_30_days_ago = entry['totalLiquidityUSD']
                break # Stop once both are found

        # calculate percentage change
        change_7d_str = "N/A"
        if tvl_7_days_ago:
            change_7d = ((current_tvl - tvl_7_days_ago) / tvl_7_days_ago) * 100
            change_7d_str = f"{change_7d:+.2f}%"

        change_30d_str = "N/A"
        if tvl_30_days_ago:
            change_30d = ((current_tvl - tvl_30_days_ago) / tvl_30_days_ago) * 100
            change_30d_str = f"{change_30d:+.2f}%"

        # generate the report
        report = (
            f"DeFiLlama TVL Analysis for {protocol_slug.title()}:\n"
            f"- Current TVL: ${current_tvl:,.2f}\n"
            f"- 7-Day TVL Change: {change_7d_str}\n"
            f"- 30-Day TVL Change: {change_30d_str}\n"
        )

        # add a qualitative summary based on the 30-day trend
        if tvl_30_days_ago and change_30d > 10:
            report += "\nINFO: The protocol is showing a strong positive TVL trend over the last month."
        elif tvl_30_days_ago and change_30d < -10:
            report += "\nWARNING: The protocol's TVL is in a significant downtrend over the last month."
        else:
            report += "\nINFO: The protocol's TVL has remained relatively stable over the last month."

        return report

    except Exception as e:
        return f"An unexpected error occurred during TVL analysis: {e}"
    
@tool
def get_protocol_revenue_analysis(protocol_slug: str) -> str:
    """
    Fetches and analyzes the daily, monthly, and total revenue for a given DeFi protocol using its DeFiLlama slug.
    This tool uses the main protocol endpoint for maximum reliability.
    """
    try:
        url = f"https://api.llama.fi/summary/fees/{protocol_slug}"
        response = requests.get(url)

        if response.status_code != 200:
            return f"Error fetching protocol data for {protocol_slug}. Status: {response.status_code}"

        data = response.json()
        
        # safely extract revenue data using .get() to avoid errors if a key is missing
        daily_revenue = data.get('total24h')
        monthly_revenue = data.get('total30d')
        total_revenue = data.get('totalAllTime')

        if monthly_revenue is None:
            return f"Incomplete revenue data for {protocol_slug}. The API did not provide monthly revenue, so annualized revenue cannot be calculated."

        # annualized revenue is most accurately calculated from the monthly figure
        annualized_revenue = monthly_revenue * 12

        report = (
            f"DeFiLlama Revenue Analysis for {protocol_slug.title()}:\n"
            f"- Most Recent Daily Revenue: ${daily_revenue:,.2f}\n"
            f"- Total Revenue (Last 30 Days): ${monthly_revenue:,.2f}\n"
            f"- Total Revenue (All Time): ${total_revenue:,.2f}\n"
            f"- Annualized Revenue (Estimate): ${annualized_revenue:,.2f}"
        )
        return report

    except Exception as e:
        return f"An unexpected error occurred during revenue analysis: {e}"
    
@tool
def get_project_identifiers(project_name: str) -> str:
    """
    Finds all necessary IDs (CoinGecko ID, contract address, DeFiLlama slugs) for a given project name.
    This should be the first tool called.
    """
    try:
        search_url = f"https://api.coingecko.com/api/v3/search?query={project_name}"
        search_response = requests.get(search_url)
        search_data = search_response.json()
        if not search_data.get('coins'):
            return f"Error: Could not find any project matching the name '{project_name}' on CoinGecko."
        
        top_result = search_data['coins'][0]
        coin_id = top_result['id']

        detail_url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        detail_response = requests.get(detail_url)
        detail_data = detail_response.json()

        platform_id = detail_data.get('asset_platform_id')
        
        contract_address = ""
        if platform_id:
            contract_address = detail_data.get('platforms', {}).get(platform_id, '')

        if not contract_address:
            return f"Found coin_id '{coin_id}', but could not find a contract address for it on its primary platform '{platform_id}'."
            
        # for defillama, the slug is often the same as the coin_id
        tvl_slug = coin_id
        revenue_slug = coin_id

        return (f"Identifiers Found for {project_name.title()}:\n"
                f"- coin_id: {coin_id}\n"
                f"- primary_platform: {platform_id}\n"
                f"- contract_address: {contract_address}\n"
                f"- tvl_slug: {tvl_slug} (Note: May need a more specific version like '{tvl_slug}-v3' or just try using the project name without any suffix.)\n"
                f"- revenue_slug: {revenue_slug}")

    except Exception as e:
        return f"An unexpected error occurred while finding project identifiers: {e}"
    
@tool
def get_macro_indicators() -> str:
    """
    Fetches key macroeconomic indicators from FRED to assess the overall market environment.
    Retrieves the Federal Funds Effective Rate (interest rates), the US Dollar Index (DXY),
    and the M2 Money Supply. This should be called to understand the macro context.
    """

    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        return "Error: FRED API key not found."
    
    base_url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        'api_key': api_key,
        'file_type': 'json',
        'sort_order': 'desc',
        'limit': 1
    }

    indicators = {
        "Federal Funds Rate": "DFF",
        "US Dollar Index (DXY)": "DTWEXBGS",
        "M2 Money Supply": "M2SL"
    }

    report = "Macroeconomic Environment Analysis:\n"

    try:
        for name, series_id in indicators.items():
            params['series_id'] = series_id
            response = requests.get(base_url, params=params)
            if response.status_code == 200:
                data = response.json()
                latest_observation = data['observations'][0]
                value = float(latest_observation['value'])
                date = latest_observation['date']

                if "Rate" in name:
                    report += f"- {name}: {value:.2f}% (as of {date})\n"
                elif "DXY" in name:
                    report += f"- {name}: {value:.2f} (as of {date})\n"
                else:
                    report += f"- {name}: {value:.2f} Billion (as of {date})\n"
            else:
                report += f"- {name}: Could not retrieve data.\n"

        fed_rate_value = float(requests.get(base_url, params={**params, 'series_id': 'DFF'}).json()['observations'][0]['value'])
        if fed_rate_value > 3.0:
            report += "\nAnalysis: Interest rates are high, suggesting a 'risk-off' environment, which is typically challenging for speculative assets like crypto."
        else:
            report += "\nAnalysis: Interest rates are low, suggesting a 'risk-on' environment, which is typically favorable for speculative assets like crypto."
            
        return report

    except Exception as e:
        return f"An error occurred during macroeconomic analysis: {e}"
    
@tool
def get_deep_tokenomics_analysis(asset_slug: str) -> str:
    """
    Fetches and analyzes deep tokenomic data, including the initial allocation to insiders,
    from the Messari API. Requires the asset's slug (e.g., 'aave').
    """
    api_key = os.getenv("MESSARI_API_KEY")
    if not api_key:
        return "Error: Messari API key not found."

    url = f"https://data.messari.io/api/v1/assets/{asset_slug}/profile"
    headers = {'x-messari-api-key': api_key}
    report = f"Deep Tokenomics Analysis for {asset_slug.title()}:\n"
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json().get('data', {})
        
        token_details = data.get('token_details', {})

        if not token_details:
            return f"No detailed token data found for {asset_slug} on Messari."

        investor_alloc = token_details.get('percentage_allocated_to_investors_from_initial_supply', 0)
        founder_alloc = token_details.get('percentage_allocated_to_organizations_or_founders_supply', 0)
        
        # calculating total insider allocation
        total_insider_alloc = (investor_alloc or 0) + (founder_alloc or 0)

        report += "Initial Allocation Breakdown:\n"
        report += f"- Investors: {investor_alloc:.2f}%\n"
        report += f"- Founders/Organization: {founder_alloc:.2f}%\n"
        report += f"\n- Total Estimated Insider Allocation: {total_insider_alloc:.2f}%\n"

        if total_insider_alloc > 40:
            report += "\nWARNING: High insider allocation (>40%). This poses a significant risk of future sell pressure and centralized influence."
        else:
            report += "\nINFO: Insider allocation appears to be within a reasonable range."
            
        return report

    except Exception as e:
        return f"An error occurred during deep tokenomics analysis: {e}"