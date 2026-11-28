#!/usr/bin/env python3
# coding=utf-8
"""This script uploads a plugin package on the server.
        Authors: A. Pasotti, V. Picavet
        git sha              : $TemplateVCSFormat
"""
import argparse
import getpass
import sys
import xmlrpc.client

# Configuration
PROTOCOL = 'https'
SERVER = 'plugins.qgis.org'
PORT = '443'
ENDPOINT = '/plugins/RPC2/'
VERBOSE = False


def main(parameters, plugin_zip):
    """Main entry point.

    :param parameters: Command line parameters.
    :param plugin_zip: Path to plugin zip archive.
    """
    address = "%s://%s:%s@%s:%s%s" % (
        PROTOCOL,
        parameters.username,
        parameters.password,
        parameters.server,
        parameters.port,
        ENDPOINT)
    print("Connecting to: %s" % hide_password(address))

    server = xmlrpc.client.ServerProxy(address, verbose=VERBOSE)

    try:
        with open(plugin_zip, 'rb') as archive:
            plugin_id, version_id = server.plugin.upload(
                xmlrpc.client.Binary(archive.read()))
        print("Plugin ID: %s" % plugin_id)
        print("Version ID: %s" % version_id)
    except xmlrpc.client.ProtocolError as err:
        print("A protocol error occurred")
        print("URL: %s" % hide_password(err.url, 0))
        print("HTTP/HTTPS headers: %s" % err.headers)
        print("Error code: %d" % err.errcode)
        print("Error message: %s" % err.errmsg)
    except xmlrpc.client.Fault as err:
        print("A fault occurred")
        print("Fault code: %d" % err.faultCode)
        print("Fault string: %s" % err.faultString)


def hide_password(url, start=6):
    """Returns the http/https url with password part replaced with '*'.

    :param url: URL to upload the plugin to.
    :type url: str

    :param start: Position of start of password.
    :type start: int
    """
    start_position = url.find(':', start) + 1
    end_position = url.find('@')
    if start_position <= 0 or end_position < start_position:
        return url
    return "%s%s%s" % (
        url[:start_position],
        '*' * (end_position - start_position),
        url[end_position:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload QGIS plugin zip archive.")
    parser.add_argument("plugin_zip", help="Path to plugin zip file")
    parser.add_argument("-w", "--password", dest="password", help="Password for plugin site")
    parser.add_argument("-u", "--username", dest="username", help="Username of plugin site")
    parser.add_argument("-p", "--port", dest="port", default=PORT, help="Server port to connect to")
    parser.add_argument("-s", "--server", dest="server", default=SERVER, help="Specify server name")
    options = parser.parse_args()

    if not options.username:
        username = getpass.getuser()
        res = input("Please enter user name [%s] : " % username)
        options.username = res if res else username
    if not options.password:
        options.password = getpass.getpass()
    if not options.plugin_zip:
        sys.exit(1)
    main(options, options.plugin_zip)
