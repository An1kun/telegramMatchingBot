import os
import aiohttp


dev = True if os.getenv('DEV') == 'yes' else False
if dev:
    debug = True if os.getenv('DEBUG') == 'yes' else False
else:
    debug = False
LOCATION_TOKEN = os.getenv('LOCATION_TOKEN')
if debug is None or dev is None or LOCATION_TOKEN is None:
    raise RuntimeError('Bad configuration')


async def get_address_by_coords(latitude: float, longitude: float, unique: bool = False) -> str:
    async with aiohttp.ClientSession(headers={'Accept-Language': 'ru'}) as session:
        async with session.get(f'http://us1.locationiq.com/v1/reverse?key=\
{LOCATION_TOKEN}&lat={latitude}&lon={longitude}&format=json&') as response:
            if debug:
                print("Status:", response.status, "Content-type:", response.headers['content-type'], flush=True)
            location_info = await response.json()
            if debug:
                print(type(location_info), location_info, flush=True)
            if unique:
                result = ''
                if location_info.get('address'):
                    if location_info['address'].get('city'):
                        result += location_info['address']['city']
                        if location_info['address'].get('country'):
                            result += ', ' + location_info['address']['country']
                    elif location_info['address'].get('town'):
                        result += location_info['address']['town']
                        if location_info['address'].get('country'):
                            result += ', ' + location_info['address']['country']
                    elif location_info['address'].get('county') \
                        and location_info['address'].get('state') \
                        and location_info['address'].get('country'):
                        result += location_info['address']['county'] + ', ' + location_info['address']['state'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('county') \
                        and location_info['address'].get('country'):
                        result += location_info['address']['county'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('state') \
                        and location_info['address'].get('country'):
                        result += location_info['address']['state'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('country'):
                        result += location_info['address']['country']
                    return result
            else:
                if location_info.get('address'):
                    if location_info['address'].get('city'):
                        return location_info['address']['city']
                    elif location_info['address'].get('town'):
                        return location_info['address']['town']
                    elif location_info['address'].get('county') \
                        and location_info['address'].get('state') \
                        and location_info['address'].get('country'):
                        return location_info['address']['county'] + ', ' + location_info['address']['state'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('county') \
                        and location_info['address'].get('country'):
                        return location_info['address']['county'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('state') \
                        and location_info['address'].get('country'):
                        return location_info['address']['state'] + ', ' + location_info['address']['country']
                    elif location_info['address'].get('country'):
                        return location_info['address']['country']
            return 'Мир'

